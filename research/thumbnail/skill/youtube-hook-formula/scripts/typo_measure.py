"""Pixel-measured typography per thumbnail. python typo_measure.py <prefix> <shard> <nshards> [limit]
-> data/typo/<prefix>_<shard>.csv (resumable; shards run as parallel processes on CPU). Detects text lines with EasyOCR (ko+en, GPU), then per line measures in pixels:
height, per-glyph advance (letter spacing + width), gap between glyph blobs, stroke thickness, fill/background contrast,
and the vertical gap to the line below (line spacing). All lengths are divided by line height so they compare across sizes."""
import csv, json, os, re, sys
import cv2, numpy as np, easyocr, torch

W, H = 640, 360
reader = None

def crop_letterbox(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); rows = np.where(g.mean(1) > 12)[0]
    return img[rows[0]:rows[-1] + 1] if len(rows) > 10 else img

def text_mask(crop):
    """Binary mask of glyph fill. Otsu splits two tones; the glyph class is the one touching the crop border less."""
    g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    _, m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = m > 0
    border = np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]])
    if border.mean() > 0.5: m = ~m  # light background -> dark glyphs are the foreground
    return m, g

def measure_line(img, box, text):
    xs, ys = [p[0] for p in box], [p[1] for p in box]
    x0, x1, y0, y1 = max(0, int(min(xs))), min(W, int(max(xs))), max(0, int(min(ys))), min(H, int(max(ys)))
    h, w = y1 - y0, x1 - x0
    if h < 8 or w < 8: return None
    crop = img[y0:y1, x0:x1]
    m, g = text_mask(crop)
    ink = m.mean()
    if not 0.05 < ink < 0.85: return None
    # glyph height from ink rows (box adds padding)
    rows = np.where(m.mean(1) > 0.02)[0]
    gh = (rows[-1] - rows[0] + 1) if len(rows) else h
    chars = re.sub(r"\s", "", text)
    n = len(chars)
    if n < 3: return None  # 1-2 glyph lines give unstable advance/gap
    advance = w / (n + 0.35 * text.strip().count(" ")) / gh  # horizontal room per glyph ÷ glyph height
    cols = m.mean(0) > 0.02
    # interior gaps between ink columns
    gaps, run, started = [], 0, False
    for c in cols:
        if c:
            if started and run: gaps.append(run)
            started, run = True, 0
        elif started: run += 1
    gap = float(np.median(gaps)) / gh if gaps else 0.0
    dist = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3)
    stroke = 2 * float(np.percentile(dist[m], 90)) / gh if m.any() else 0.0
    fg, bgv = g[m].mean(), g[~m].mean() if (~m).any() else 0
    hangul = len(re.findall(r"[가-힣]", chars)) / n
    return dict(x0=x0, x1=x1, y0=y0, y1=y1, gh=gh, n=n, advance=advance, gap=gap, stroke=stroke,
                contrast=abs(fg - bgv) / 255, hangul=hangul)

def measure(path):
    img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    if img is None: return None
    img = cv2.resize(crop_letterbox(img), (W, H))
    res = reader.readtext(img, paragraph=False)
    lines = []
    for box, text, conf in res:
        if conf < 0.01: continue  # stylized headlines read with low confidence; box + glyph count are still usable
        r = measure_line(img, box, text)
        if r: lines.append(r)
    out = dict(n_lines=len(lines))
    if not lines: return out
    lines.sort(key=lambda r: -r["gh"])
    main = lines[0]  # headline = tallest line
    big = [r for r in lines if r["gh"] >= 0.6 * main["gh"]]  # headline-sized lines
    wsum = sum(r["n"] for r in big)
    avg = lambda k: sum(r[k] * r["n"] for r in big) / wsum
    # line spacing: vertical gap between stacked headline-sized lines that overlap horizontally
    lg = []
    bs = sorted(big, key=lambda r: r["y0"])
    for a, b in zip(bs, bs[1:]):
        if min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]) > 0:
            lg.append((b["y0"] - a["y1"]) / ((a["gh"] + b["gh"]) / 2))
    out.update(head_h_pct=100 * main["gh"] / H, head_n=main["n"], big_lines=len(big),
               advance=avg("advance"), gap=avg("gap"), stroke=avg("stroke"), contrast=avg("contrast"),
               hangul=avg("hangul"), line_gap=float(np.median(lg)) if lg else "",
               size_ratio=main["gh"] / lines[-1]["gh"] if len(lines) > 1 else 1.0,
               text_area_pct=100 * sum((r["x1"] - r["x0"]) * (r["y1"] - r["y0"]) for r in lines) / (W * H),
               head_cx=(main["x0"] + main["x1"]) / 2 / W, head_cy=(main["y0"] + main["y1"]) / 2 / H)
    return out

if __name__ == "__main__":
    prefix, shard, nsh = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else None
    torch.set_num_threads(max(1, 12 // nsh))
    items = json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8"))[:limit][shard::nsh]
    os.makedirs("data/typo", exist_ok=True)
    path = f"data/typo/{prefix}_{shard}.csv"
    done = set()
    if os.path.exists(path):
        done = {r["video_id"] for r in csv.DictReader(open(path, encoding="utf-8"))}
    reader = easyocr.Reader(["ko", "en"], gpu=False, verbose=False)
    keys = ["video_id", "n_lines", "head_h_pct", "head_n", "big_lines", "advance", "gap", "stroke", "contrast", "hangul",
            "line_gap", "size_ratio", "text_area_pct", "head_cx", "head_cy"]
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, keys)
        if new: wr.writeheader()
        for k, it in enumerate(items):
            if it["video_id"] in done: continue
            try: r = measure(it["file"])
            except Exception as e: print("ERR", it["video_id"], e); continue
            if r is None: continue
            wr.writerow({"video_id": it["video_id"], **r}); f.flush()
            if k % 200 == 0: print(prefix, k, len(items), flush=True)
