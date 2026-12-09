"""Inter-tagger agreement: second independent tagging (data/tags_rel) vs original (data/tags).
python rel_agree.py title|vision -> prints per-field agreement, kappa (categorical/bool), within-1 + spearman (scales)"""
import glob, json, sys
from collections import Counter
from scipy.stats import spearmanr
kind = sys.argv[1]
def load(pat):
    out = {}
    for f in glob.glob(pat):
        for l in open(f, encoding="utf-8"):
            try: d = json.loads(l); out[d["video_id"]] = d
            except Exception: pass
    return out
a, b = load(f"data/tags/*_{kind}_*.jsonl"), load(f"data/tags_rel/rel_{kind}_*.jsonl")
ids = [i for i in b if i in a]
print(f"{kind}: {len(ids)} items double-tagged\n| field | type | agree | kappa / within1 | spearman |\n|---|---|---|---|---|")
def kappa(x, y):
    n = len(x); po = sum(p == q for p, q in zip(x, y)) / n
    cx, cy = Counter(x), Counter(y); pe = sum(cx[k] * cy[k] for k in cx) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else 1.0
for f in sorted(b[ids[0]]):
    if f in ("video_id", "text_ocr", "logo_text", "promise", "template", "title"): continue
    x = [a[i].get(f) for i in ids]; y = [b[i].get(f) for i in ids]
    xs, ys = [str(v) for v in x], [str(v) for v in y]
    agree = sum(p == q for p, q in zip(xs, ys)) / len(ids)
    num = [(p, q) for p, q in zip(x, y) if isinstance(p, (int, float)) and isinstance(q, (int, float)) and not isinstance(p, bool)]
    if len(num) >= len(ids) * .6 and len({p for p, _ in num}) > 2:
        w1 = sum(abs(p - q) <= 1 for p, q in num) / len(num); r = spearmanr(*zip(*num)).correlation
        print(f"| {f} | scale | {agree:.0%} | ±1: {w1:.0%} | {r:.2f} |")
    else:
        print(f"| {f} | cat | {agree:.0%} | κ={kappa(xs, ys):.2f} | |")
