"""Merge prefixes into one analysis set: python merge_prefix.py <out> <feat_prefixes,> <thumb_prefixes,>
Writes data/<out>_feat.csv, data/<out>_pixels.csv, thumbs/<out>/manifest.json (deduped by video_id)."""
import csv, json, os, sys
out, feats, thumbs = sys.argv[1], sys.argv[2].split(","), sys.argv[3].split(",")
def cat(paths, dst):
    seen, rows, keys = set(), [], None
    for p in paths:
        if not os.path.exists(p): continue
        for r in csv.DictReader(open(p, encoding="utf-8-sig")):
            if r["video_id"] in seen: continue
            seen.add(r["video_id"]); rows.append(r); keys = keys or list(r.keys())
    w = csv.DictWriter(open(dst, "w", encoding="utf-8-sig", newline=""), keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    return len(rows)
print("feat", cat([f"data/{p}_feat.csv" for p in feats], f"data/{out}_feat.csv"))
print("pixels", cat([f"data/{p}_pixels.csv" for p in thumbs], f"data/{out}_pixels.csv"))
os.makedirs(f"thumbs/{out}", exist_ok=True); seen, man = set(), []
for p in thumbs:
    for i in json.load(open(f"thumbs/{p}/manifest.json", encoding="utf-8")):
        if i["video_id"] not in seen: seen.add(i["video_id"]); man.append(i)
json.dump(man, open(f"thumbs/{out}/manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("manifest", len(man))
