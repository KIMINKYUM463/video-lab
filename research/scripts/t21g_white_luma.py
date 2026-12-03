"""흰 배경 슬라이드 연속 구간(luma 높음, 전면 컷 없이 이어짐) 길이: 정지 run 이 아이콘 등장으로 끊겨도 슬라이드 전체 길이를 잰다."""
import json
from pathlib import Path
import numpy as np
WORK = Path(r"C:/Users/김인겸/Desktop/shorts-templates/lab-work")
# 기준: 눈 확인한 흰 슬라이드 시각의 luma
probe = {"P8": 93.0, "P12": 115.0, "P6": 622.0, "P3": 660.0, "P5": 226.0, "P10": 370.0}
out = {}
for v in [f"P{i}" for i in range(3, 13)]:
    c = np.loadtxt(WORK / f"인터뷰짬뽕_{v}/frame_diff.csv", delimiter=",", skiprows=1)
    t, luma = c[:, 1], c[:, 4]
    if v in probe:
        print(v, "probe luma", round(float(luma[np.searchsorted(t, probe[v])]), 1))
    white = luma > 215
    runs, s = [], None
    for ti, w in zip(t, white):
        if w and s is None: s = ti
        elif not w and s is not None: runs.append((s, ti)); s = None
    if s is not None: runs.append((s, t[-1]))
    runs = [(round(a, 1), round(b - a, 1)) for a, b in runs if b - a >= 3]
    out[v] = runs
    durs = [d for _, d in runs]
    print(v, "n>=3s", len(runs), "n>=8s", sum(d >= 8 for d in durs), "max", max(durs, default=0), "total", round(sum(durs), 1), runs[:12])
(WORK / "t21g/white_slides.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
