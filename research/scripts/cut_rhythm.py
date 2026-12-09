"""레퍼런스 vs ep7 컷 리듬 실측. usage: python cut_rhythm.py  (lab-work 기존 words/frames.json만 사용)"""
import sys; sys.stdout.reconfigure(encoding="utf-8")
import bisect, json, re, sys, statistics as st
from pathlib import Path
W = Path(__file__).resolve().parents[3] / "lab-work"
J = lambda p: json.loads(p.read_text(encoding="utf-8"))
pc = lambda a, q: sorted(a)[min(len(a) - 1, int(q * len(a)))] if a else float("nan")

from functools import lru_cache
@lru_cache(None)
def measure(d):
    ws = [w for s in J(d/"words.json")["segments"] for w in s["words"]]
    fr = J(d/"frames.json"); cuts = [c["t"] for c in fr["cuts"]]
    dur = ws[-1]["t1"] if ws else 0
    gaps = [b["t0"]-a["t1"] for a, b in zip(ws, ws[1:]) if b["t0"]-a["t1"] > 0.02]
    ends = [w['t1'] for w in ws]
    inw = off = 0; offs = []
    for t in cuts:
        i = bisect.bisect(ends, t)  # ends 정렬 가정(whisper 순서)
        n = min(ws[max(0, i-2):i+2], key=lambda w: abs(t-w["t1"]), default=None)
        if n: offs.append((t-n["t1"])*1000)
        if any(w["t0"] < t < w["t1"] for w in ws[max(0, i-2):i+2]): inw += 1
    # talking-head shot = 샷 길이 중 단어 구간이 60% 이상
    b = [0]+cuts+[max(dur, cuts[-1] if cuts else 0)]; th = []
    for x, y in zip(b, b[1:]):
        if y-x < 0.2: continue
        i = bisect.bisect(ends, x)
        sp = sum(max(0, min(w["t1"], y)-max(w["t0"], x)) for w in ws[i:] if w["t0"] < y)
        if sp/(y-x) >= 0.6: th.append(y-x)
    return gaps, len(cuts), inw, offs, th

def agg(dirs):
    G, C, I, O, T = [], 0, 0, [], []
    for d in dirs:
        g, c, i, o, t = measure(d); G += g; C += c; I += i; O += o; T += t
    return G, C, I, O, T

def row(name, dirs):
    G, C, I, O, T = agg(dirs)
    ab = [abs(x) for x in O]
    return (f"| {name} | {len(dirs)} | {len(G)} | {st.median(G)*1000:.0f} / {pc(G,.9)*1000:.0f} / {max(G)*1000:.0f} | "
            f"{C} | {I/C*100:.0f}% | {st.median(O):.0f} / {st.median(ab):.0f} | {st.mean(T):.2f} ({len(T)}) |")

if __name__ == "__main__":
    ours = ("new_full_v5",)
    refs = [d for d in sorted(W.iterdir()) if (d/"words.json").exists() and (d/"frames.json").exists()
            and (re.fullmatch(r"[\w-]{11}", d.name) or d.name.startswith("외주편집본")) and not d.name.startswith("new_")]
    print("| 대상 | 영상수 | 단어간 gap수 | gap 중앙/p90/max ms | 컷수 | 단어 안 컷 | 컷-단어끝 오프셋 중앙/|중앙| ms | talking-head 평균샷 s (n) |")
    print("|---|---|---|---|---|---|---|---|")
    print(row("레퍼런스", refs)); print(row("ep7 v5", [W/"new_full_v5"]))
    A = agg(refs); O = A[3]; print("ref offset ms p10/p50/p90:", pc(O,.1), pc(O,.5), pc(O,.9))
    print("ref gap p50/p75/p90/p95:", [round(pc(A[0],q)*1000) for q in (.5,.75,.9,.95)])
    print("refs:", len(refs), [d.name for d in refs])
