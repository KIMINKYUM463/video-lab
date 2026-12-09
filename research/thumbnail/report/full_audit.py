"""Within-channel sign test for every value of every vision tag field. python full_audit.py <prefix> -> data/<prefix>_full_audit.md
A value counts for a channel only if that channel has thumbnails with and without it; win = with-median > without-median."""
import csv, collections, glob, hashlib, json, sys, statistics as st
from scipy.stats import binomtest
prefix = sys.argv[1]
rows = list(csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig")))
perf = {r["video_id"]: float(r["perf"]) for r in rows}; ch = {r["video_id"]: r["channel_id"] for r in rows}
man = {i["video_id"]: i["file"] for i in json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8"))}
vis = {}
for f in glob.glob("data/tags/*_vision_*.jsonl"):
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l); vis[d["video_id"]] = d
        except Exception: pass
V, seen = [], set()
for v in man:
    if v in vis and v in perf:
        h = hashlib.md5(open(man[v], "rb").read()).hexdigest()
        if h not in seen: seen.add(h); V.append(v)
BUCKET = {"text_height_pct": [0, 10, 15, 20, 30, 101], "outline_px_ratio": [0, 1, 4, 8, 99], "n_chars_total": [0, 1, 8, 13, 19, 31, 999],
          "text_area_pct": [0, 1, 10, 20, 35, 101], "main_face_area_pct": [0, 1, 10, 25, 101], "title_text_overlap": [0, 1, 31, 61, 101],
          "max_chars_per_line": [0, 1, 6, 9, 13, 999]}
SKIP = {"video_id", "text_ocr", "emphasized_word", "logo_text", "one_line_hook"}
def val(d, k):
    x = d.get(k)
    if k in BUCKET and isinstance(x, (int, float)):
        b = BUCKET[k]
        for lo, hi in zip(b, b[1:]):
            if lo <= x < hi: return f"{lo}-{hi - 1}"
    return json.dumps(x, ensure_ascii=False) if isinstance(x, (list, dict)) else str(x)
fields = sorted({k for v in V for k in vis[v]} - SKIP)
bych = collections.defaultdict(list)
for v in V: bych[ch[v]].append(v)
out = []
for k in fields:
    vals = collections.Counter(val(vis[v], k) for v in V)
    for x, n in vals.items():
        if n < 30 or x in ("None", "null"): continue
        win = tot = 0
        for c, vs in bych.items():
            a = [perf[v] for v in vs if val(vis[v], k) == x]; b = [perf[v] for v in vs if val(vis[v], k) != x]
            if a and b and st.median(a) != st.median(b): tot += 1; win += st.median(a) > st.median(b)
        if tot < 15: continue
        p = binomtest(win, tot).pvalue
        out.append((p, k, x, n, win, tot))
out.sort()
s = lambda p: "★" if p < .01 else "☆" if p < .05 else ""
L = [f"# 채널 내 비교 전수 검사: {prefix}", "", f"썸네일 {len(V)}장(중복 제거), 채널 {len(bych)}개. 필드 {len(fields)}개의 값마다 '같은 채널에서 이 값이 있는 썸네일 vs 없는 썸네일' 중앙 perf 비교.",
     f"검사 {len(out)}개. 우연히 p<0.05가 나올 기대 개수 ≈ {len(out) * 0.05:.0f}개이므로, ☆ 하나만으로는 약하다. ★ 위주로 읽는다.", "",
     "| 필드 | 값 | n | 이긴 채널/비교 가능 | 승률 | p |", "|---|---|---|---|---|---|"]
L += [f"| {k} | {x} | {n} | {w}/{t} | {w / t:.0%} | {p:.2g} {s(p)} |" for p, k, x, n, w, t in out if p < .1]
open(f"data/{prefix}_full_audit.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print(prefix, len(out), "tests,", sum(p < .01 for p, *_ in out), "★,", sum(.01 <= p < .05 for p, *_ in out), "☆")
