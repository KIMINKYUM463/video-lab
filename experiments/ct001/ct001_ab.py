"""CT-001 A/B 실험: 완성본 mp4 만으로 '문장 사이 쉼에 걸린 화면 컷'을 다음 첫 단어 도중으로 늦춘다.

방법(소스 프로젝트 없이 가능한 범위):
- 전면 컷(area>=0.3)이 단어 밖(쉼)에 있고, 다음 단어가 컷 뒤 MAX_LEAD 안에 시작하며,
  컷 직전 화면이 정지(앞 0.4s diff 평균 < 0.5)인 경우만 고른다.
- 컷을 다음 단어 시작 + min(단어길이/2, 0.25s) 로 옮기고, 그 사이는 나가는 화면의 마지막 프레임을 유지한다.
  나가는 화면이 이미 정지라 정지 프레임 유지는 눈에 안 띈다. 소리는 손대지 않는다(원본 그대로).
- 들어오는 화면은 앞부분(옮긴 길이)만 안 보인다. 입모양 싱크는 그대로(시간축 이동 없음).

사용:
  python experiments/ct001/ct001_ab.py plan   WORKDIR               # 전체 후보 목록
  python experiments/ct001/ct001_ab.py cut    SOURCE T0 T1 OUT/A_original.mp4   # A
  python analyze/vlab.py all OUT/A_original.mp4                                 # A 측정
  python experiments/ct001/ct001_ab.py render WORKDIR(A 측정) OUT/A_original.mp4 OUT   # B
WORKDIR = vlab 결과 폴더(frames.json, frame_diff.csv, words.json, probe.json).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

MAX_LEAD = 0.8   # 컷 뒤 다음 단어가 이 안에 시작해야 함. 더 긴 쉼은 의도된 끊김일 수 있어 둔다 (CT-001 avoid_when)
STILL = 0.5      # compare.py 의 '움직임' 문턱과 같음


def load(wd):
    wd = Path(wd)
    fr = json.loads((wd / "frames.json").read_text(encoding="utf-8"))
    pr = json.loads((wd / "probe.json").read_text(encoding="utf-8"))
    wj = json.loads((wd / "words.json").read_text(encoding="utf-8"))
    ws = [w for s in wj["segments"] for w in s["words"]]
    diff = np.loadtxt(wd / "frame_diff.csv", delimiter=",", skiprows=1)[:, 2]
    return fr, pr, ws, diff


def inside(t, ws):
    return any(w["t0"] + 0.03 < t < w["t1"] - 0.03 for w in ws)


def candidates(fr, pr, ws, diff):
    fps = pr["fps"]
    full = [c for c in fr["cuts"] if c["area"] >= 0.3]
    out = []
    for i, c in enumerate(full):
        t = c["frame"] / fps
        if inside(t, ws):
            continue
        nxt = next((w for w in ws if w["t0"] >= t - 0.03), None)
        if not nxt or nxt["t0"] - t > MAX_LEAD:
            continue
        f = c["frame"]
        tail = diff[max(0, f - int(0.4 * fps)):f]
        if len(tail) == 0 or tail.mean() >= STILL:
            continue
        new_t = nxt["t0"] + min((nxt["t1"] - nxt["t0"]) / 2, 0.25)
        new_f = int(round(new_t * fps))
        nxt_cut = full[i + 1]["frame"] if i + 1 < len(full) else 10**9
        if new_f >= nxt_cut - int(0.5 * fps):
            continue
        out.append({"frame": f, "t": round(t, 3), "new_frame": new_f, "new_t": round(new_f / fps, 3),
                    "shift_s": round((new_f - f) / fps, 3), "word": nxt["w"], "tail_diff": round(float(tail.mean()), 3)})
    return out


ENC = ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k"]


def cut(video, t0, t1, out):
    """A: 구간을 CFR 로 잘라 다시 인코딩. B 는 A 를 vlab 으로 잰 결과(같은 프레임 번호 체계)로 만든다.
    원본 측정으로 바로 자르면 VFR 원본에서 vlab 프레임 번호가 밀려 정지 프레임이 들어오는 화면을 붙잡았다 (1차 시도)."""
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t0), "-to", str(t1), "-i", str(video),
                    "-fps_mode", "cfr", *ENC, str(out)], check=True)


def render(wd, video, outdir):
    fr, pr, ws, diff = load(wd)
    fps = pr["fps"]
    f0, f1 = 0, len(diff)
    cands = candidates(fr, pr, ws, diff)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    enc = ENC
    # B: 조각 [시작, 컷) + 마지막 프레임 유지(옮긴 길이) → 다음 조각은 옮긴 컷부터
    parts, start = [], f0
    for c in cands:
        hold = c["new_frame"] - c["frame"]
        parts.append(f"[0:v]trim=start_frame={start}:end_frame={c['frame']},setpts=PTS-STARTPTS,"
                     f"tpad=stop_mode=clone:stop={hold}[p{len(parts)}]")
        start = c["new_frame"]
    parts.append(f"[0:v]trim=start_frame={start}:end_frame={f1},setpts=PTS-STARTPTS[p{len(parts)}]")
    n = len(parts)
    fc = ";".join(parts) + ";" + "".join(f"[p{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v];" \
        f"[0:a]atrim={f0 / fps}:{f1 / fps},asetpts=PTS-STARTPTS[a]"
    b = outdir / "B_ct001.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-filter_complex", fc,
                    "-map", "[v]", "-map", "[a]", *enc, str(b)], check=True)
    # 정답(구간 기준 시각): QC 가 B 에서 이 시각에 컷이 있는지 확인한다
    rel = [{**c, "t_rel": round((c["frame"] - f0) / fps, 3), "new_t_rel": round((c["new_frame"] - f0) / fps, 3)} for c in cands]
    (outdir / "edits.json").write_text(json.dumps({"video": str(video), "fps": fps,
                                                   "moved_cuts": rel}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"moved {len(cands)} cuts → {b}")


def selfcheck():
    ws = [{"w": "가", "t0": 1.0, "t1": 1.4}, {"w": "나.", "t0": 2.0, "t1": 2.6}]
    fr = {"cuts": [{"frame": 54, "area": 0.9}, {"frame": 33, "area": 0.1}]}  # 1.8s 쉼 컷 / 작은 변화
    c = candidates(fr, {"fps": 30}, ws, np.zeros(200))
    assert len(c) == 1 and c[0]["new_frame"] == round((2.0 + 0.25) * 30), c
    assert not candidates(fr, {"fps": 30}, ws, np.ones(200))  # 나가는 화면이 움직이면 제외
    assert not inside(1.8, ws) and inside(1.2, ws)


if __name__ == "__main__":
    selfcheck()
    if sys.argv[1] == "plan":
        cs = candidates(*load(sys.argv[2]))
        for c in cs:
            print(c)
        print(len(cs), "candidates")
    elif sys.argv[1] == "cut":
        cut(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5])
    else:
        render(sys.argv[2], sys.argv[3], sys.argv[4])
