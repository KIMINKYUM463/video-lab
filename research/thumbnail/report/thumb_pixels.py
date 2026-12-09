"""Pixel-level thumbnail metrics. python thumb_pixels.py <prefix> -> data/<prefix>_pixels.csv"""
import csv, json, sys
import cv2, numpy as np

prefix = sys.argv[1]
items = json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8"))
face_cc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
HUES = ["red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink"]

def hue_name(h):  # opencv hue 0-179
    for lim, n in ((5, "red"), (15, "orange"), (32, "yellow"), (80, "green"), (95, "cyan"), (130, "blue"), (150, "purple"), (170, "pink")):
        if h < lim: return n
    return "red"

def crop_letterbox(img):
    # sd/hq thumbnails carry black bars; trim rows that are near-black
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); rows = np.where(g.mean(1) > 12)[0]
    return img[rows[0]:rows[-1] + 1] if len(rows) > 10 else img

out = []
for it in items:
    img = cv2.imdecode(np.fromfile(it["file"], np.uint8), cv2.IMREAD_COLOR)  # imread fails on non-ASCII Windows paths
    if img is None: continue
    img = cv2.resize(crop_letterbox(img), (640, 360))
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    b, g, r = [img[..., i].astype(np.float32) for i in range(3)]
    rg, yb = r - g, 0.5 * (r + g) - b
    colorful = np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)  # Hasler-Suesstrunk
    edges = cv2.Canny(gray, 100, 200)
    faces = face_cc.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
    fa = sorted(((w * h) / (640 * 360), x + w / 2, y + h / 2) for x, y, w, h in faces)[::-1]
    sat = hsv[..., 1] > 90
    hist = {n: 0 for n in HUES}
    for h in hsv[..., 0][sat & (hsv[..., 2] > 60)].astype(int)[::7]:
        hist[hue_name(h)] += 1
    tot = max(sum(hist.values()), 1)
    px = img.reshape(-1, 3).astype(np.float32)[::23]
    _, lab, cen = cv2.kmeans(px, 5, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1), 3, cv2.KMEANS_PP_CENTERS)
    order = np.bincount(lab.ravel(), minlength=5).argsort()[::-1]
    pal = ["#%02x%02x%02x" % tuple(int(v) for v in cen[i][::-1]) for i in order]
    ys, xs = np.nonzero(edges)
    out.append({"video_id": it["video_id"], "group": it["group"], "perf": it["perf"],
                "brightness": round(float(hsv[..., 2].mean()), 1), "contrast": round(float(gray.std()), 1),
                "saturation": round(float(hsv[..., 1].mean()), 1), "colorfulness": round(float(colorful), 1),
                "edge_density": round(float((edges > 0).mean()), 4),
                "edge_cx": round(float(xs.mean() / 640), 3) if len(xs) else 0.5,
                "edge_cy": round(float(ys.mean() / 360), 3) if len(ys) else 0.5,
                "dark_ratio": round(float((hsv[..., 2] < 50).mean()), 3), "white_ratio": round(float(((hsv[..., 2] > 220) & (hsv[..., 1] < 30)).mean()), 3),
                "n_faces_cv": len(fa), "face_area_max": round(fa[0][0], 4) if fa else 0,
                "face_cx": round(fa[0][1] / 640, 3) if fa else "", "face_cy": round(fa[0][2] / 360, 3) if fa else "",
                **{f"hue_{n}": round(hist[n] / tot, 3) for n in HUES}, "sat_px_ratio": round(float(sat.mean()), 3),
                "palette": " ".join(pal)})
with open(f"data/{prefix}_pixels.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
print(len(out), "rows")
