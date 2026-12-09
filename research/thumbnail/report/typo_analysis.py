"""Analyse pixel typography. python typo_analysis.py <prefix> -> data/<prefix>_typo.md
1) validity: pixel metric vs the eye-tag it should track (Spearman / median per tag value)
2) effect: quintiles of each metric, median perf vs rest (Mann-Whitney), deduped by image md5"""
import csv, glob, hashlib, json, sys, statistics as st
import numpy as np
from scipy.stats import mannwhitneyu, spearmanr

prefix = sys.argv[1]
perf = {r["video_id"]: float(r["perf"]) for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig"))}
man = {i["video_id"]: i["file"] for i in json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8"))}
vis = {}
for f in glob.glob("data/tags/*_vision_*.jsonl"):
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l); vis[d["video_id"]] = d
        except Exception: pass
rows, seen = [], set()
for f in sorted(glob.glob(f"data/typo/{prefix}_*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        v = r["video_id"]
        if v not in perf or v not in man: continue
        h = hashlib.md5(open(man[v], "rb").read()).hexdigest()
        if h in seen: continue
        seen.add(h); r["perf"] = perf[v]; rows.append(r)

def num(r, k):
    try: return float(r[k])
    except (ValueError, KeyError, TypeError): return None
def star(p): return "★" if p < .01 else "☆" if p < .05 else ""

txt = [r for r in rows if int(r["n_lines"]) > 0]
L = [f"# 픽셀 실측 타이포: {prefix}", "",
     f"썸네일 {len(rows)}장(중복 제거), 글자 줄이 잡힌 것 {len(txt)}장. 길이는 모두 '글자 높이' 대비 비율.", "",
     "- advance: 글자 한 개가 차지하는 가로 폭 ÷ 글자 높이 (자간 + 글자 폭. 작을수록 빽빽)",
     "- gap: 글자 덩어리 사이 빈 칸 중앙값 ÷ 글자 높이 (순수 자간에 가까움)",
     "- stroke: 획 두께 ÷ 글자 높이 (굵기. 외곽선이 같은 톤이면 포함)",
     "- line_gap: 위아래 큰 글자 줄 사이 간격 ÷ 글자 높이 (행간. 음수 = 겹침)",
     "- head_h_pct: 가장 큰 글자 줄 높이 ÷ 썸네일 높이 (%)",
     "- size_ratio: 가장 큰 줄 ÷ 가장 작은 줄 높이 (크기 대비)",
     "- contrast: 글자색과 배경 밝기 차이 (0~1)", ""]

# 1) validity
L += ["## 1. 눈 태깅과 맞는지 (타당도)", "", "| 픽셀 지표 | 눈 태그 | 태그 값별 중앙값 | Spearman ρ | n |", "|---|---|---|---|---|"]
ORD = {"letter_spacing": ["very_tight", "tight", "normal", "wide"], "line_spacing": ["overlap", "tight", "normal", "wide"],
       "font_weight": [1, 2, 3, 4, 5]}
for m, tag in [("advance", "letter_spacing"), ("gap", "letter_spacing"), ("line_gap", "line_spacing"),
               ("stroke", "font_weight"), ("head_h_pct", "text_height_pct")]:
    pairs = [(vis[r["video_id"]].get(tag), num(r, m)) for r in txt if r["video_id"] in vis]
    pairs = [(t, x) for t, x in pairs if t is not None and x is not None]
    if not pairs: continue
    if tag in ORD:
        o = ORD[tag]; pairs = [(o.index(t), x) for t, x in pairs if t in o]
        cells = ", ".join(f"{o[k]} {st.median([x for t, x in pairs if t == k]):.2f}" for k in range(len(o)) if any(t == k for t, _ in pairs))
    else:
        pairs = [(float(t), x) for t, x in pairs]; cells = "-"
    rho = spearmanr([t for t, _ in pairs], [x for _, x in pairs])[0]
    L.append(f"| {m} | {tag} | {cells} | {rho:.2f} | {len(pairs)} |")
L.append("")

# 2) effect by quintile
L += ["## 2. 구간별 성과 (5분위, 해당 구간 vs 나머지)", ""]
for m in ["advance", "gap", "stroke", "line_gap", "head_h_pct", "size_ratio", "contrast", "text_area_pct", "big_lines", "n_lines", "head_n", "head_cx", "head_cy"]:
    src = rows if m in ("n_lines", "text_area_pct") else txt
    vals = [(num(r, m), r["perf"]) for r in src]
    vals = [(x, p) for x, p in vals if x is not None]
    if len(vals) < 100: continue
    xs = np.array([x for x, _ in vals])
    cuts = np.unique(np.quantile(xs, [0, .2, .4, .6, .8, 1]))
    L += [f"### {m} (n={len(vals)}, 중앙값 {np.median(xs):.2f})", "", "| 구간 | n | 중앙 perf | vs 나머지 | p |", "|---|---|---|---|---|"]
    for a, b in zip(cuts, cuts[1:]):
        last = b == cuts[-1]
        g = [p for x, p in vals if a <= x and (x <= b if last else x < b)]
        o = [p for x, p in vals if not (a <= x and (x <= b if last else x < b))]
        if len(g) < 20 or len(o) < 20: continue
        pv = mannwhitneyu(g, o).pvalue
        L.append(f"| {a:.2f}~{b:.2f} | {len(g)} | {st.median(g):.2f} | {st.median(g) / st.median(o):.2f}x | {pv:.2g} {star(pv)} |")
    L.append("")
open(f"data/{prefix}_typo.md", "w", encoding="utf-8").write("\n".join(L))
print(f"{prefix}: {len(rows)} thumbs, {len(txt)} with text -> data/{prefix}_typo.md")

# 3) within-channel: per channel Spearman(metric, perf); count channels with positive rho (sign test)
from scipy.stats import binomtest
ch = {r["video_id"]: r["channel_id"] for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig"))}
L = ["", "## 3. 같은 채널 안에서 (채널마다 지표와 perf의 순위상관, 썸네일 6장 이상 채널)", "",
     "| 지표 | 채널 수 | 양(+)의 상관 채널 | 채널 상관 중앙값 | 부호검정 p | 해석 |", "|---|---|---|---|---|---|"]
for m in ["advance", "gap", "stroke", "line_gap", "head_h_pct", "size_ratio", "contrast", "text_area_pct", "big_lines", "n_lines", "head_n", "head_cy"]:
    by = {}
    for r in txt:
        x = num(r, m)
        if x is not None: by.setdefault(ch[r["video_id"]], []).append((x, r["perf"]))
    rhos = []
    for c, xs in by.items():
        if len(xs) < 6 or len(set(x for x, _ in xs)) < 3: continue
        rho = spearmanr([x for x, _ in xs], [p for _, p in xs])[0]
        if rho == rho and rho != 0: rhos.append(rho)
    if len(rhos) < 15: continue
    pos = sum(r > 0 for r in rhos); pv = binomtest(pos, len(rhos)).pvalue
    hint = ("클수록 유리" if pos / len(rhos) > .5 else "작을수록 유리") if pv < .05 else "차이 없음"
    L.append(f"| {m} | {len(rhos)} | {pos} ({pos / len(rhos):.0%}) | {np.median(rhos):+.3f} | {pv:.2g} {star(pv)} | {hint} |")
open(f"data/{prefix}_typo.md", "a", encoding="utf-8").write("\n".join(L) + "\n")
