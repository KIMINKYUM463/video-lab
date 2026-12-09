"""Full video descriptions. python collect_desc.py <prefix> [per_channel=40] [limit] -> data/desc/<prefix>.jsonl (resumable)
Reads the watch page and takes ytInitialPlayerResponse.videoDetails.shortDescription (the full description text)."""
import collections, csv, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
prefix = sys.argv[1]
per = int(sys.argv[2]) if len(sys.argv) > 2 else 40
limit = int(sys.argv[3]) if len(sys.argv) > 3 else None
rows = list(csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig")))
byc = collections.defaultdict(list)
for r in rows: byc[r["channel_id"]].append(r["video_id"])
ids = [v for vs in byc.values() for v in vs[:per]][:limit]
os.makedirs("data/desc", exist_ok=True)
path = f"data/desc/{prefix}.jsonl"
done = set()
if os.path.exists(path):
    for l in open(path, encoding="utf-8"):
        try: done.add(json.loads(l)["video_id"])
        except Exception: pass
if os.path.exists("data/desc/rss.jsonl"):
    for l in open("data/desc/rss.jsonl", encoding="utf-8"): done.add(json.loads(l)["video_id"])
todo = [v for v in ids if v not in done]
SLEEP, WORKERS = float(os.environ.get("SLEEP", 0)), int(os.environ.get("WORKERS", 8))  # watch pages 429 at 8 workers; SLEEP=3 WORKERS=1 is safe
print(prefix, len(ids), "target,", len(todo), "to fetch", flush=True)
HDR = {"User-Agent": "Mozilla/5.0", "Accept-Language": "ko-KR,ko;q=0.9", "Cookie": "CONSENT=YES+1"}
RX = re.compile(r'"shortDescription":"((?:[^"\\]|\\.)*)"')

def get(v):
    time.sleep(SLEEP)
    for t in range(3):
        try:
            html = urllib.request.urlopen(urllib.request.Request(f"https://www.youtube.com/watch?v={v}&hl=ko", headers=HDR), timeout=20).read().decode("utf-8", "ignore")
            m = RX.search(html)
            return {"video_id": v, "description": json.loads(f'"{m.group(1)}"') if m else None}
        except Exception:
            time.sleep(30 + 60 * t)  # 429 backoff
    return None

with open(path, "a", encoding="utf-8") as f, ThreadPoolExecutor(WORKERS) as ex:
    n = miss = 0
    for r in ex.map(get, todo):
        n += 1
        if r is None or r["description"] is None: miss += 1
        if r: f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
        if n % 500 == 0: print(prefix, n, len(todo), "miss", miss, flush=True)
print(prefix, "done", n, "miss", miss)
