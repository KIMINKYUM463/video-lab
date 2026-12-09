"""Strict free-word test: '공개' was counted as a free word by the spec; re-test with real giveaway words only.
python strict_free.py <prefix>"""
import csv, glob, json, re, sys, statistics as st
from scipy.stats import mannwhitneyu
p = sys.argv[1]
perf = {r["video_id"]: float(r["perf"]) for r in csv.DictReader(open(f"data/{p}_feat.csv", encoding="utf-8-sig"))}
vis = {}
for f in glob.glob("data/tags/*_vision_*.jsonl"):
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l); vis[d["video_id"]] = d
        except Exception: pass
STRICT = re.compile(r"무료|공짜|FREE|free|0원|드립니다|드려요|나눔|증정|선물|배포")
REVEAL = re.compile(r"공개")
ids = [i for i in perf if i in vis]
def ocr(i): return str(vis[i].get("text_ocr") or "")
for name, rx in [("strict_free", STRICT), ("reveal_only", REVEAL)]:
    a = [perf[i] for i in ids if rx.search(ocr(i))]; b = [perf[i] for i in ids if not rx.search(ocr(i))]
    if len(a) >= 8:
        print(f"{p} {name}: n={len(a)} med={st.median(a):.2f} vs {st.median(b):.2f} ratio={st.median(a)/st.median(b):.2f} p={mannwhitneyu(a,b).pvalue:.2g}")
    else: print(f"{p} {name}: n={len(a)} (too few)")
a = [perf[i] for i in ids if vis[i].get("free_word_in_thumb") is True]; b = [perf[i] for i in ids if vis[i].get("free_word_in_thumb") is not True]
print(f"{p} spec_free_word: n={len(a)} ratio={st.median(a)/st.median(b):.2f} p={mannwhitneyu(a,b).pvalue:.2g}")
