"""T0007: 실제 발화로 QC-001(말끝 잘림 탐지) 재현율·정밀도 측정.

원본 = 레퍼런스 인터뷰 FfWQMdOH5LY 300~420s (사람 발화, 원본 영상은 읽기만).
words.json 에서 뒤에 쉼(≥0.3s)이 있는 단어 10개를 골라 단어 중간(50%)에서 소리를 끊고
다음 단어 시작 20ms 전까지를 '배경'으로 바꾼다. 배경 3종:
  zero  = 디지털 무음 (가장 쉬운 경우)
  room  = -55 dBFS 잡음 (실내 잡음 수준)
  bgm   = 전 구간에 -30 dBFS 잡음 깔고 같은 처리 (배경음 위 컷)
정답 = 끊은 시각. 탐지 = vlab.audio 의 abrupt_end 가 정답 ±50ms 안.
python tests/bench_qc001_truncation.py   → ../lab-work/t0007/result.json, 표 출력
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analyze"))
import vlab

SRC = vlab.WORK / "refs" / "FfWQMdOH5LY.mp4"
T0, T1 = 300.0, 420.0
OUT = vlab.WORK / "t0007"
OUT.mkdir(parents=True, exist_ok=True)
SR = 48000


def pick_points(ws, n=10):
    cand = [(a, b) for a, b in zip(ws, ws[1:])
            if T0 + 2 < a["t0"] and b["t0"] < T1 - 2 and b["t0"] - a["t1"] >= 0.3 and a["t1"] - a["t0"] >= 0.2]
    idx = np.linspace(0, len(cand) - 1, n).round().astype(int)
    return [cand[i] for i in idx]


def cand_ends(db, speech, hop_s, min_total=12, conc=0.8):
    """후보 규칙(v0.2 시험): 150ms 안 전체 하강 ≥min_total dB 중 conc 이상이 20ms 안에 일어나면 끊김.
    자연 감쇠는 30~100ms 에 걸쳐 퍼지고, 하드 컷은 배경 위에서도 한두 창에 몰린다는 가정."""
    out, k, n = [], 1, len(db)
    while k < n - 16:
        if db[k - 1] > speech - 20:
            tot = db[k - 1] - db[k:k + 15].min()
            d2 = db[k - 1] - db[k + 1]
            if tot >= min_total and d2 >= conc * tot and db[k + 1:k + 15].max() < db[k - 1] - conc * tot + 3:
                out.append(round(k * hop_s, 3)); k += 15; continue
        k += 1
    return out


def score(ends, truth):
    hit = [c for c in truth if any(abs(e - c) <= 0.05 for e in ends)]
    fp = [e for e in ends if not any(abs(e - c) <= 0.05 for c in truth)]
    return len(hit), len(fp)


def write_wav(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", str(path)],
                   input=x.astype(np.float32).tobytes(), check=True)


def main():
    seg = OUT / "src.wav"
    if not seg.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(T0), "-t", str(T1 - T0), "-i", str(SRC),
                        "-ac", "1", "-ar", str(SR), str(seg)], check=True)
    x, _ = vlab.read_audio(seg)
    ws = [w for s in json.loads((vlab.WORK / "FfWQMdOH5LY" / "words.json").read_text(encoding="utf-8"))["segments"]
          for w in s["words"]]
    pts = pick_points(ws)
    truth = [round(a["t0"] + 0.5 * (a["t1"] - a["t0"]) - T0, 3) for a, _ in pts]
    rng = np.random.default_rng(7)
    res = {"source": f"FfWQMdOH5LY {T0}-{T1}s", "truth_s": truth,
           "words": [a["w"] for a, _ in pts], "variants": {}}
    for name, floor_db, bed_db in [("orig", None, None), ("zero", None, None), ("room", -55, None), ("bgm40", -40, -40), ("bgm30", -30, -30)]:
        y = x.copy()
        if bed_db is not None:
            y = y + rng.normal(0, 10 ** (bed_db / 20), len(y))
        if name != "orig":
            for (a, b), c in zip(pts, truth):
                i0, i1 = int(c * SR), int((b["t0"] - T0 - 0.02) * SR)
                y[i0:i1] = 0 if floor_db is None else rng.normal(0, 10 ** (floor_db / 20), i1 - i0)
        p = OUT / f"cut_{name}.wav"
        write_wav(p, y)
        au = vlab.audio(p)
        ends = [e["t"] for e in au["abrupt"] if e["kind"] == "abrupt_end"]
        hit = [c for c in truth if any(abs(e - c) <= 0.05 for e in ends)] if name != "orig" else []
        fp = [e for e in ends if name == "orig" or not any(abs(e - c) <= 0.05 for c in truth)]
        db, hop = vlab.rms_db(y.astype(np.float32), SR)
        ce = cand_ends(db, au["speech_level_dbfs_p90"], hop / SR)
        ch, cf = score(ce, truth if name != "orig" else [])
        res["variants"][name] = {"recall": f"{len(hit)}/{len(truth)}" if name != "orig" else "-",
                                 "false_pos": len(fp), "abrupt_end": ends, "speech_p90": au["speech_level_dbfs_p90"],
                                 "cand_recall": f"{ch}/{len(truth)}" if name != "orig" else "-", "cand_false_pos": cf, "cand_ends": ce}
        print(f"{name:5s} QC-001 recall {res['variants'][name]['recall']:>5s} fp {len(fp)} | 후보 recall {res['variants'][name]['cand_recall']:>5s} fp {cf}")
    # 후보 규칙 오탐: 자르지 않은 원본 전체(40분 자연 발화). QC-001 은 vlab all 결과 abrupt_end 0건.
    full, _ = vlab.read_audio(SRC)
    db, hop = vlab.rms_db(full, SR)
    fe = cand_ends(db, json.loads((vlab.WORK / "FfWQMdOH5LY" / "audio.json").read_text(encoding="utf-8"))["speech_level_dbfs_p90"], hop / SR)
    res["full_natural"] = {"minutes": round(len(full) / SR / 60, 1), "cand_false_pos": len(fe), "cand_ends": fe[:30]}
    print(f"원본 전체 {res['full_natural']['minutes']}분 후보 오탐 {len(fe)}건 ({len(fe) / (len(full) / SR / 60):.2f}/분)")
    vlab.save(OUT, "result.json", res)
    return res


if __name__ == "__main__":
    r = main()
    v = r["variants"]
    assert v["orig"]["false_pos"] == 0, "자연 발화에서 오탐"
    assert v["zero"]["recall"] == "10/10", "디지털 무음 컷도 못 잡음"
