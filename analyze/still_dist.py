"""정지 구간 분포 비교 (T0005/H2). python analyze/still_dist.py <이름>... → research/findings/ 표.
정지 = frame_diff.csv 의 diff<0.5 가 이어진 구간. 이벤트 = frames.json 하드 변화(cuts) + motion_runs."""
import json, sys
from pathlib import Path
import numpy as np
W = Path(__file__).resolve().parents[2] / "lab-work"

def runs(t, diff, thr=0.5):
    out, s = [], None
    for ti, st in zip(t, diff < thr):
        if st and s is None: s = ti
        elif not st and s is not None: out.append(ti - s); s = None
    if s is not None: out.append(t[-1] - s)
    return np.array(out)

def row(n):
    d = W / n
    a = np.loadtxt(d / "frame_diff.csv", delimiter=",", skiprows=1)
    t, diff = a[:, 1], a[:, 2]
    dur, mins = t[-1], t[-1] / 60
    r = runs(t, diff)
    fr = json.loads((d / "frames.json").read_text(encoding="utf-8"))
    ev = len(fr["cuts"]) + len(fr["motion_runs"])
    # 변화 간격: 하드변화+움직임 시작 시각을 합쳐 정렬한 이벤트 사이 간격
    ts = sorted([c["t"] for c in fr["cuts"]] + [m.get("t0", m.get("start", 0)) if isinstance(m, dict) else m[0] for m in fr["motion_runs"]])
    gap = np.diff([0] + ts + [dur])
    p = lambda x, q: round(float(np.percentile(x, q)), 1) if len(x) else 0
    return [n, round(mins, 1), round(float((diff < 0.5).mean()), 2), round(r.max(), 1) if len(r) else 0,
            p(r, 90), round(float(r[r >= 3].sum() / dur * 100), 1) if len(r) else 0,
            round(float((r >= 3).sum() / mins), 2), round(ev / mins, 1), p(gap, 50), p(gap, 90), round(gap.max(), 1)]

H = ["영상", "길이(분)", "정지프레임비율", "정지 최장(s)", "정지구간 p90(s)", "≥3s정지 시간비(%)", "≥3s정지 횟수/분", "편집이벤트/분", "변화간격 중앙(s)", "변화간격 p90(s)", "변화간격 최장(s)"]
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [row(n) for n in sys.argv[1:]]
    out = "| " + " | ".join(H) + " |\n|" + "---|" * len(H) + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in rows)
    print(out)
