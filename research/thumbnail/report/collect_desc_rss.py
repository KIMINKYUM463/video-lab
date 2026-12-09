"""Full descriptions of each channel's latest 15 videos from the channel RSS feed (not rate-limited like watch pages).
python collect_desc_rss.py freeAll sideF -> appends to data/desc/rss.jsonl (skips channels already fetched)"""
import csv, html, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
chans = []
for p in sys.argv[1:]:
    for r in csv.DictReader(open(f"data/{p}_feat.csv", encoding="utf-8-sig")):
        if r["channel_id"] not in chans: chans.append(r["channel_id"])
path = "data/desc/rss.jsonl"; os.makedirs("data/desc", exist_ok=True)
done = set()
if os.path.exists(path):
    for l in open(path, encoding="utf-8"): done.add(json.loads(l)["channel_id"])
ENTRY = re.compile(r"<yt:videoId>([^<]+)</yt:videoId>.*?<media:description>(.*?)</media:description>", re.S)

def get(cid):
    for t in range(3):
        try:
            x = urllib.request.urlopen(urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}",
                                       headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode("utf-8")
            return cid, [(v, html.unescape(d)) for v, d in ENTRY.findall(x)]
        except Exception:
            time.sleep(3 + 5 * t)
    return cid, None

todo = [c for c in chans if c not in done]
print(len(chans), "channels,", len(todo), "to fetch", flush=True)
with open(path, "a", encoding="utf-8") as f, ThreadPoolExecutor(4) as ex:
    fail = 0
    for cid, items in ex.map(get, todo):
        if items is None: fail += 1; continue
        for v, d in items: f.write(json.dumps({"channel_id": cid, "video_id": v, "description": d}, ensure_ascii=False) + "\n")
        f.flush()
print("done, failed channels:", fail)
