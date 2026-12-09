"""Split work for vision/title agents. python make_batches.py <prefix> <thumbs_per_batch> <titles_per_batch>
-> work/<prefix>/vision_XXX.jsonl and work/<prefix>/titles_XXX.jsonl. Skips ids already tagged (any prefix)."""
import csv, glob, json, os, random, shutil, sys
from collections import defaultdict

prefix, TB, LB = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
w = f"work/{prefix}"; shutil.rmtree(w, ignore_errors=True); os.makedirs(w); os.makedirs("data/tags", exist_ok=True)

def tagged(kind):
    ids = set()
    for f in glob.glob(f"data/tags/*_{kind}_*.jsonl"):  # tags are keyed by video_id, shared across prefixes
        for l in open(f, encoding="utf-8"):
            try: ids.add(json.loads(l)["video_id"])
            except Exception: pass
    return ids

tv = tagged("vision")
items = [i for i in json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8")) if i["video_id"] not in tv]
for k in range(0, len(items), TB):
    with open(f"{w}/vision_{k // TB:03d}.jsonl", "w", encoding="utf-8") as f:
        for i in items[k:k + TB]:
            f.write(json.dumps({"file": i["file"], "video_id": i["video_id"], "title": i["title"]}, ensure_ascii=False) + "\n")

tt = tagged("title")
random.seed(7)
byc = defaultdict(list)
for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig")):
    byc[r["channel_id"]].append(r)
rows = []
for vs in byc.values():  # per channel: top 15 + bottom 15 + random 20 by perf
    vs.sort(key=lambda r: -float(r["perf"]))
    rest = vs[15:-15]
    pick = vs[:15] + vs[-15:] + random.sample(rest, min(20, len(rest)))
    rows += [r for r in {r["video_id"]: r for r in pick}.values() if r["video_id"] not in tt]
for k in range(0, len(rows), LB):
    with open(f"{w}/titles_{k // LB:03d}.jsonl", "w", encoding="utf-8") as f:
        for r in rows[k:k + LB]:
            f.write(json.dumps({"video_id": r["video_id"], "title": r["title"]}, ensure_ascii=False) + "\n")
print(f"vision batches {-(-len(items) // TB)} ({len(items)}), title batches {-(-len(rows) // LB)} ({len(rows)})")
