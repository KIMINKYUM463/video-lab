"""Join perf + pixel metrics + vision tags + title tags; test every attribute against performance.
python analyze_tags.py <prefix> -> data/<prefix>_tag_report.md, data/<prefix>_joined.csv

Two lenses:
 A) thumbnails: hi (channel top-N) vs lo (channel bottom-N) share of each attribute value -> lift
 B) titles: every long-form video, median perf when attribute present vs absent, Mann-Whitney p."""
import csv, glob, json, sys, statistics as st
from collections import defaultdict, Counter
from scipy.stats import mannwhitneyu, fisher_exact

prefix = sys.argv[1]
perf = {r["video_id"]: r for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig"))}
man = {i["video_id"]: i for i in json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8"))}

def load(kind):
    out = {}
    for f in sorted(glob.glob(f"data/tags/*_{kind}_*.jsonl")):  # keyed by video_id, shared across prefixes
        for l in open(f, encoding="utf-8"):
            try:
                d = json.loads(l); out[d["video_id"]] = d
            except Exception:
                pass
    return out

vis, tit = load("vision"), load("title")
pix = {r["video_id"]: r for r in csv.DictReader(open(f"data/{prefix}_pixels.csv", encoding="utf-8-sig"))} \
    if glob.glob(f"data/{prefix}_pixels.csv") else {}

def values(v):
    """Turn one tag value into a list of categorical tokens."""
    if isinstance(v, list): return [str(x) for x in v] or ["(empty)"]
    if isinstance(v, bool) or v is None or isinstance(v, str): return [str(v)]
    return None  # numeric: handled separately

L = [f"# 태그 분석: {prefix}", ""]

# ---------- A) thumbnails hi vs lo ----------
ids = [i for i in vis if i in man]
hi = [i for i in ids if man[i]["group"] == "hi"]; lo = [i for i in ids if man[i]["group"] == "lo"]
L += [f"## A. 썸네일: 채널 내 상위 {len(hi)}장 vs 하위 {len(lo)}장", "",
      "lift = 상위 비율 ÷ 하위 비율. ★ = Fisher p<0.01, ☆ = p<0.05", ""]
skip = {"video_id", "text_ocr", "one_line_hook", "emphasized_word", "object_type"}
keys = sorted({k for i in ids for k in vis[i]} - skip)
num_rows = []
for k in keys:
    nums = [(vis[i].get(k), man[i]["group"]) for i in ids if isinstance(vis[i].get(k), (int, float)) and not isinstance(vis[i].get(k), bool)]
    if len(nums) > len(ids) * .5:
        h = [v for v, g in nums if g == "hi"]; l = [v for v, g in nums if g == "lo"]
        if len(h) > 5 and len(l) > 5:
            num_rows.append((k, st.mean(h), st.mean(l), mannwhitneyu(h, l).pvalue))
        continue
    ch, cl = Counter(), Counter()
    for i in ids:
        vs = values(vis[i].get(k))
        if vs is None: continue
        (ch if man[i]["group"] == "hi" else cl).update(set(vs))
    rows = []
    for val in set(ch) | set(cl):
        a, b = ch[val], cl[val]
        if a + b < 15: continue
        p = fisher_exact([[a, len(hi) - a], [b, len(lo) - b]])[1]
        rows.append(((a / len(hi)) / max(b / len(lo), 1e-3), val, a / len(hi) * 100, b / len(lo) * 100, p))
    if rows:
        L += [f"### {k}", "", "| 값 | 상위% | 하위% | lift | p |", "|---|---|---|---|---|"]
        for lift, val, a, b, p in sorted(rows, reverse=True):
            L.append(f"| {val} | {a:.1f} | {b:.1f} | {lift:.2f} | {p:.2g}{' ★' if p < .01 else ' ☆' if p < .05 else ''} |")
        L.append("")
L += ["### 수치형 태그 (평균: 상위 vs 하위)", "", "| 태그 | 상위 | 하위 | p |", "|---|---|---|---|"]
for k, h, l, p in sorted(num_rows, key=lambda x: x[3]):
    L.append(f"| {k} | {h:.2f} | {l:.2f} | {p:.2g}{' ★' if p < .01 else ''} |")

if pix:
    L += ["", "### 픽셀 수치 (평균: 상위 vs 하위)", "", "| 지표 | 상위 | 하위 | p |", "|---|---|---|---|"]
    pr = []
    for k in next(iter(pix.values())):
        if k in ("video_id", "group", "perf", "palette", "face_cx", "face_cy"): continue
        h = [float(pix[i][k]) for i in pix if pix[i]["group"] == "hi"]; l = [float(pix[i][k]) for i in pix if pix[i]["group"] == "lo"]
        pr.append((mannwhitneyu(h, l).pvalue, k, st.mean(h), st.mean(l)))
    for p, k, h, l in sorted(pr):
        L.append(f"| {k} | {h:.3f} | {l:.3f} | {p:.2g}{' ★' if p < .01 else ''} |")

# ---------- B) titles: perf present vs absent ----------
tid = [i for i in tit if i in perf]
L += ["", f"## B. 제목 태그 vs 성과 ({len(tid)}개 영상, 성과 = 조회수 ÷ 채널 중앙값)", ""]
P = {i: float(perf[i]["perf"]) for i in tid}
for k in sorted({k for i in tid for k in tit[i]} - {"video_id", "template", "promise", "subject_persona"}):
    sample = [tit[i].get(k) for i in tid]
    if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in sample if x is not None) and k not in ("money_amount_krw",):
        g = defaultdict(list)
        for i in tid:
            if tit[i].get(k) is not None: g[tit[i][k]].append(P[i])
        L += [f"### {k}", "", "| 값 | n | 중앙 성과 |", "|---|---|---|"]
        L += [f"| {v} | {len(g[v])} | {st.median(g[v]):.2f} |" for v in sorted(g)] + [""]
        continue
    buckets = defaultdict(list)
    for i in tid:
        vs = values(tit[i].get(k))
        if k == "money_amount_krw":
            m = tit[i].get(k) or 0
            vs = ["없음" if not m else "<100만" if m < 1e6 else "100만~1천만" if m < 1e7 else "1천만~1억" if m < 1e8 else "1억+"]
        for v in set(vs or []): buckets[v].append(i)
    rows = []
    for v, members in buckets.items():
        if len(members) < 20: continue
        ms = set(members); yes = [P[i] for i in members]; no = [P[i] for i in tid if i not in ms]
        if not no: continue
        rows.append((st.median(yes) / st.median(no), v, len(yes), st.median(yes), mannwhitneyu(yes, no).pvalue))
    if rows:
        L += [f"### {k}", "", "| 값 | n | 중앙 성과 | vs 나머지 | p |", "|---|---|---|---|---|"]
        for lift, v, n, m, p in sorted(rows, reverse=True):
            L.append(f"| {v} | {n} | {m:.2f} | {lift:.2f}x | {p:.2g}{' ★' if p < .01 else ' ☆' if p < .05 else ''} |")
        L.append("")

# templates of breakout videos
tp = sorted(((P[i], tit[i].get("template", ""), perf[i]["title"]) for i in tid), reverse=True)
L += ["### 성과 상위 5% 제목의 뼈대 공식", ""] + [f"- {p:.1f}x · `{t}` ← {ti}" for p, t, ti in tp[:max(20, len(tp) // 20)]]

# ---------- joined csv ----------
with open(f"data/{prefix}_joined.csv", "w", encoding="utf-8-sig", newline="") as f:
    allk = ["video_id", "channel", "title", "views", "perf", "group"]
    vk = sorted({k for d in vis.values() for k in d} - {"video_id"}); tk = sorted({k for d in tit.values() for k in d} - {"video_id"})
    w = csv.writer(f); w.writerow(allk + ["v_" + k for k in vk] + ["t_" + k for k in tk])
    for i, r in perf.items():
        if i not in vis and i not in tit: continue
        w.writerow([i, r["channel"], r["title"], r["views"], r["perf"], man.get(i, {}).get("group", "")] +
                   [json.dumps(vis.get(i, {}).get(k), ensure_ascii=False) for k in vk] +
                   [json.dumps(tit.get(i, {}).get(k), ensure_ascii=False) for k in tk])
open(f"data/{prefix}_tag_report.md", "w", encoding="utf-8").write("\n".join(L))
print(f"vision {len(ids)} title {len(tid)} -> data/{prefix}_tag_report.md")
