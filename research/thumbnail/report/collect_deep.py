"""Generic deep collector (resumable, writes as it goes).
python collect_deep.py <prefix> <min_subs> <n_videos> <targets_file> [search_keywords_file]
targets_file: channel id (UC...) or @handle per line (may be missing).
keywords_file: each line searched (ytsearch80) to discover channels; cached in data/<prefix>_candidates.txt.
Output (appended per channel): data/<prefix>_channels.csv, data/<prefix>_videos.csv
idx = upload order (0 = newest) so newest uploads (views still climbing) can be excluded."""
import csv, json, subprocess, sys, os, threading
from concurrent.futures import ThreadPoolExecutor, as_completed

prefix, MIN_SUBS, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs("data", exist_ok=True)
CAND, CH, VI = f"data/{prefix}_candidates.txt", f"data/{prefix}_channels.csv", f"data/{prefix}_videos.csv"
CHECKED = f"data/{prefix}_checked.txt"

def ytdlp_json(args, ko=True, timeout=300):
    ea = ["--extractor-args", "youtube:lang=ko"] if ko else []
    try:
        r = subprocess.run(["yt-dlp", "--flat-playlist", "-J", "--no-warnings", *ea, *args], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    return json.loads(r.stdout.decode("utf-8")) if r.returncode == 0 and r.stdout else None

if os.path.exists(CAND):
    targets = [l.strip() for l in open(CAND, encoding="utf-8") if l.strip()]
else:
    targets = [l.strip().lstrip("@") for l in open(sys.argv[4], encoding="utf-8")] if os.path.exists(sys.argv[4]) else []
    if len(sys.argv) > 5:
        kws = [l.strip() for l in open(sys.argv[5], encoding="utf-8") if l.strip()]
        def one(kw):
            d = ytdlp_json([f"ytsearch80:{kw}"])
            return [e["channel_id"] for e in (d or {}).get("entries", []) if e.get("channel_id")]
        with ThreadPoolExecutor(6) as ex:
            for ids in ex.map(one, kws):
                targets += ids
    targets = list(dict.fromkeys(t for t in targets if t))
    open(CAND, "w", encoding="utf-8").write("\n".join(targets))
done = set(l.strip() for l in open(CHECKED, encoding="utf-8")) if os.path.exists(CHECKED) else set()
todo = [t for t in targets if t not in done]
print("candidates", len(targets), "todo", len(todo), flush=True)

lock = threading.Lock()
seen = set()
if os.path.exists(CH):
    seen = {r["channel_id"] for r in csv.DictReader(open(CH, encoding="utf-8-sig"))}

def url(t):
    return f"https://www.youtube.com/channel/{t}/videos" if t.startswith("UC") else f"https://www.youtube.com/@{t}/videos"

def append(path, rows):
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8-sig" if new else "utf-8", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        if new: w.writeheader()
        w.writerows(rows)

def work(t):
    # subscriber count only parses in the default (English) UI; Korean titles need lang=ko
    head = ytdlp_json(["--playlist-items", "1:1", url(t)], ko=False, timeout=120)
    subs = (head or {}).get("channel_follower_count") or 0
    res = None
    if head and subs >= MIN_SUBS and head.get("channel_id") not in seen:
        # English UI parses view counts but auto-translates titles; Korean UI keeps titles but loses view counts
        en = ytdlp_json(["--playlist-items", f"1:{N}", url(t)], ko=False)
        d = ytdlp_json(["--playlist-items", f"1:{N}", url(t)])
        if en and d:
            cid = head["channel_id"]
            ko_title = {e["id"]: e.get("title", "") for e in d.get("entries", [])}
            vids = [{"channel_id": cid, "channel": d.get("channel"), "subs": subs, "idx": i, "video_id": e["id"],
                     "title": ko_title.get(e["id"], e.get("title", "")), "views": e["view_count"], "duration": e.get("duration") or 0}
                    for i, e in enumerate(en.get("entries", [])) if e.get("view_count") is not None]
            with lock:
                if cid not in seen and vids:
                    seen.add(cid)
                    append(CH, [{"channel_id": cid, "channel": d.get("channel"), "subs": subs,
                                 "description": (head.get("description") or "")[:300].replace("\n", " ")}])
                    append(VI, vids)
                    res = (d.get("channel"), subs, len(vids))
    with lock:
        open(CHECKED, "a", encoding="utf-8").write(t + "\n")
    return res

n_ok = 0
with ThreadPoolExecutor(int(os.environ.get("WORKERS", 8))) as ex:
    for i, fut in enumerate(as_completed([ex.submit(work, t) for t in todo])):
        r = fut.result()
        if r:
            n_ok += 1; print("ok", *r, flush=True)
        if i % 50 == 0:
            print(f"progress {i}/{len(todo)} kept {n_ok}", flush=True)
print("DONE kept", len(seen), "channels", flush=True)
