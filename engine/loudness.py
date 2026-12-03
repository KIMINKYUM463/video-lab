"""섞인 오디오 음량 맞추기 (preset: presets/audio/mixed-loudness-16.json).

python engine/loudness.py <입력영상> <출력영상>
영상 스트림은 copy, 오디오만 압축 → 자동 이득 → 리미터. 결과 LUFS/TP/LRA 를 출력하고 목표 밖이면 종료코드 1.
"""
import json, re, subprocess, sys
from pathlib import Path

PRESET = json.loads((Path(__file__).parent.parent / "presets/audio/mixed-loudness-16.json").read_text(encoding="utf-8-sig"))


def measure(path, af=None):
    """ebur128 로 I/LRA/TP 측정. af 를 주면 그 필터를 거친 소리를 잰다."""
    chain = (af + "," if af else "") + "ebur128=peak=true"
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", chain, "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    summary = err[err.rfind("Summary:"):]
    get = lambda k: float(re.search(rf"{k}:\s+(-?[\d.]+|-inf)", summary).group(1))
    return {"integrated_lufs": get("I"), "lra_lu": get("LRA"), "true_peak_dbtp": get("Peak")}


def fix(src, dst, p=PRESET):
    t = p["targets"]
    pre = measure(src, p["compressor"])
    lim = p["limiter"]
    chain = lambda g: f'{p["compressor"]},volume={g:.1f}dB,{lim}'
    gain = t["integrated_lufs"] - pre["integrated_lufs"]

    def fit(gain):
        # 리미터가 깎는 양은 소리마다 달라서 전체 체인을 재고 이득을 보정한다.
        # 피크가 큰 소재는 비선형이라 1회로 안 맞는다(T0039 1206m: 1회 -14.4, 목표 -14.0) → 최대 3회
        for _ in range(3):
            d = t["integrated_lufs"] - measure(src, chain(gain))["integrated_lufs"]
            if abs(d) <= 0.1:
                break
            gain += d
        return gain

    gain = fit(gain)
    has_video = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=index",
                                "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip()
    vmap = ["-map", "0:v", "-c:v", "copy"] if has_video else []
    # AAC 인코딩 후 TP 가 리미터 천장보다 0.5~3.6 dB 높게, 일정하지 않게 나온다(T0037 실측) → 인코딩 뒤 재고 천장을 낮춰 최대 2번 다시 한다
    # 천장을 낮추면 리미터가 더 깎아 LUFS 가 내려가므로(T0039 1206m: -14.7) 이득을 다시 맞춘다
    for i in range(3):
        if i:
            lim = re.sub(r"limit=([\d.]+)", lambda m: f"limit={float(m.group(1)) * 10 ** (-(over + 0.3) / 20):.3f}", lim, count=1)
            gain = fit(gain)
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src), *vmap, "-map", "0:a",
                        "-af", chain(gain), *p["audio_codec"], str(dst)], check=True)
        out = measure(dst)
        over = out["true_peak_dbtp"] - t["true_peak_max_dbtp"]
        if over <= 0:
            break
    out["limiter"] = re.search(r"alimiter=[^,]*", lim).group(0)
    out["gain_db"] = round(gain, 1)
    out["ok"] = (abs(out["integrated_lufs"] - t["integrated_lufs"]) <= t["tolerance_lu"]
                 and out["true_peak_dbtp"] <= t["true_peak_max_dbtp"])
    out["lra_ok"] = out["lra_lu"] <= t["lra_max_lu"]  # 섞인 오디오에선 못 맞출 수 있음 (preset notes)
    return out


if __name__ == "__main__":
    r = fix(sys.argv[1], sys.argv[2])
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(0 if r["ok"] else 1)
