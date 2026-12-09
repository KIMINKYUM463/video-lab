"""줌/하드컷/스무스 모션 빈도 실측. usage: python zoom_rhythm.py  (lab-work 기존 frames.json + gemini_0.0-120.0.json만 사용)"""
import sys; sys.stdout.reconfigure(encoding="utf-8")
import json, re, statistics as st
from pathlib import Path
W = Path(__file__).resolve().parents[3] / "lab-work"
J = lambda p: json.loads(p.read_text(encoding="utf-8"))
ZOOM = re.compile(r"줌|확대|zoom|punch|푸시|push.?in|크롭|crop|스케일업|클로즈업", re.I)
PCT = re.compile(r"(\d{2,3})\s*%")
T = 120.0  # gemini 구간

def one(d):
    fr = J(d/"frames.json"); g = d/"gemini_0.0-120.0.json"
    dur = min(T, J(d/"probe.json")["duration_s"]) if (d/"probe.json").exists() else T
    cuts = [c for c in fr["cuts"] if c["t"] < dur]
    runs = [r for r in fr["motion_runs"] if r["t0"] < dur]
    z, pcts, sc = 0, [], 0
    if g.exists():
        for s in J(g)["result"].get("scenes", []):
            sc += 1; txt = " ".join(str(s.get(k, "")) for k in ("technique", "motion", "what_on_screen"))
            if ZOOM.search(txt):
                z += 1; pcts += [int(x) for x in PCT.findall(txt) if 100 < int(x) < 200]
    return dur, len(cuts), sum(c["kind"] == "scene" for c in cuts), len(runs), z, sc, pcts, g.exists()

def row(name, ds):
    R = [one(d) for d in ds]; m = sum(r[0] for r in R) / 60
    gm = sum(r[0] for r in R if r[7]) / 60 or float("nan")
    p = [x for r in R for x in r[6]]
    return (f"| {name} | {len(R)} | {m:.1f} | {sum(r[1] for r in R)/m:.1f} | {sum(r[2] for r in R)/m:.1f} | "
            f"{sum(r[3] for r in R)/m:.1f} | {sum(r[4] for r in R if r[7])/gm:.1f} | {sum(r[5] for r in R if r[7])/gm:.1f} | {p or '-'} |")

if __name__ == "__main__":
    refs = [d for d in sorted(W.iterdir()) if (d/"frames.json").exists() and (d/"gemini_0.0-120.0.json").exists()]
    print("| 대상 | n | 분량(분) | 하드변화/분 | 그중 scene/분 | motion_run/분 | gemini 줌언급/분 | gemini 장면/분 | 줌 % 언급 |"); print("|---|---|---|---|---|---|---|---|---|")
    print(row("레퍼런스(gemini有)", refs))
    ours = W/"new_full_v4"; print(row("ep7 new_full_v4 (첫120s, gemini無)", [ours]))
    print([d.name for d in refs])
