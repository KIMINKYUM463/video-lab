"""전체 ref subs.json 자막 스타일 분포 (기존 데이터만). python research/scripts/subtitle_style_dist.py > out.md
구간 단위 가중. color: segment.color 없으면 rgb로 white/yellow 판정. 
outline = ring_luma<100 (글자 바로 바깥이 어두움: 테두리/그림자 있음)
box(proxy) = ring<60 and far<60 (글자 바깥 넓은 영역도 균일하게 어두움 -> 박스 가능성, 확정 아님)"""
import json, glob, numpy as np
from pathlib import Path
W = Path(__file__).resolve().parents[3] / "lab-work"
S, refs = [], 0
for f in sorted(glob.glob(str(W / "*" / "subs.json"))):
    d = json.load(open(f, encoding="utf8"))
    if d["segments"]: refs += 1
    S += d["segments"]
def col(s):
    if s.get("color"): return s["color"]
    r, g, b = s["rgb"]
    return "white" if min(r, g, b) >= 225 else ("yellow" if r >= 190 and g >= 150 and b <= 140 else "other")
a = lambda k: np.array([s[k] for s in S if s.get(k) is not None], float)
q = lambda x, p: np.percentile(x, p)
row = lambda n, x, u="": f"| {n} | {q(x,10):.2f}{u} | {q(x,50):.2f}{u} | {q(x,90):.2f}{u} |"
print(f"refs={refs}, segments={len(S)}\n\n| 지표 | p10 | 중앙 | p90 |\n|---|---|---|---|")
print(row("글자 줄높이 % of H", a("line_h_ratio") * 100, "%"))
print(row("하단 여백 %", a("bottom_margin_ratio") * 100, "%"))
print(row("구간 길이 s", a("dur"), "s"))
n = len(S)
for k in (1, 2, 3): print(f"줄수 {k}: {sum(s['lines']==k for s in S)/n:.1%}")
c = [col(s) for s in S]
for k in ("white", "yellow", "other"): print(f"색 {k}: {c.count(k)/n:.1%}")
ring = a("ring_luma"); far = a("far_luma")
print(f"outline(ring<100): {(ring<100).mean():.1%}")
print(f"box proxy(ring<60&far<60): {np.mean([(s['ring_luma'] or 255)<60 and (s['far_luma'] or 255)<60 for s in S]):.1%}")
