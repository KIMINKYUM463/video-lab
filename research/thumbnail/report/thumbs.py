"""Download hi-res thumbnails for top/bottom performers.
python thumbs.py <prefix> <n_top> <n_bottom>
Reads data/<prefix>_feat.csv (from titles.py). Writes thumbs/<prefix>/{hi,lo}_<id>.jpg + thumbs/<prefix>/manifest.json"""
import csv, json, os, re, sys, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

prefix, NT, NB = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
FORCE = re.compile(os.environ["FORCE_RE"]) if os.environ.get("FORCE_RE") else None
d = f"thumbs/{prefix}"; os.makedirs(d, exist_ok=True)
by = defaultdict(list)
for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig")):
    r["perf"] = float(r["perf"]); by[r["channel_id"]].append(r)
picks = []
for vs in by.values():
    if len(vs) < int(os.environ.get("MIN_N", 15)): continue
    vs.sort(key=lambda r: -r["perf"])
    picks += [(r, "hi") for r in vs[:NT]] + [(r, "lo") for r in vs[-NB:]]
    if FORCE:  # also every video whose title matches FORCE_RE (e.g. free-offer videos), grouped by perf
        got = {r["video_id"] for r, _ in picks}
        picks += [(r, "hi" if r["perf"] >= 1 else "lo") for r in vs if FORCE.search(r["title"]) and r["video_id"] not in got]

def get(p):
    r, tag = p
    fn = f"{d}/{r['video_id']}.jpg"  # no group in name: vision tagging stays blind
    if not os.path.exists(fn):
        for q in ("maxresdefault", "sddefault", "hqdefault"):  # sd/hq are 4:3 letterboxed; maxres is 16:9
            try:
                urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{r['video_id']}/{q}.jpg", fn); break
            except Exception:
                continue
        else:
            return None
    return {"file": os.path.abspath(fn), "video_id": r["video_id"], "group": tag, "channel": r["channel"],
            "subs": r["subs"], "title": r["title"], "views": r["views"], "perf": round(r["perf"], 2)}

with ThreadPoolExecutor(16) as ex:
    items = [x for x in ex.map(get, picks) if x]
json.dump(items, open(f"{d}/manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(items), "thumbs")
