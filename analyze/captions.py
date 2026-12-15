"""자막 측정 (색·배경 무관): 등장/퇴장 프레임, bbox, 글자 높이 비율, 색, OCR 문구. 전 프레임을 본다.

python analyze/captions.py <영상> --band 0,0.15 [--no-ocr]
→ ../lab-work/<이름>/captions.json, captions_frames.csv, captions_crops/<구간번호>.png

방법: 띠(band) 안 luma 에 blackhat(밝은 배경 위 어두운 글자) + tophat(어두운 배경 위 밝은 글자) → 획 굵기보다 큰
면(카드·배경)은 지워지고 획만 남는다. 프레임마다 글자 마스크를 만들고, 이웃 프레임 마스크 IoU 가 떨어지면 자막 교체로 본다.
OCR 은 Windows 내장(analyze/ocr_win.ps1), 구간마다 대표 프레임 1장만.
subs.py(흰 글자+테두리, 6fps 샘플) 와 달리 색 가정이 없고 프레임 단위다. 대신 띠를 사람이 정해 줘야 한다.
한계: 띠 안에 자막 말고 다른 글자/선이 있으면 같이 잡힌다(bbox 가 커짐) → 정답 영상으로 확인한 띠만 신뢰.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2

sys.path.insert(0, str(Path(__file__).parent))
from vlab import probe, out_dir, save

K = cv2.getStructuringElement(cv2.MORPH_RECT, (21, 21))  # 획 굵기(42px 굵은 한글 ~9px)보다 커야 획이 남는다


def glyph_mask(rgb, thr=40, polarity="auto"):
    """획 픽셀 마스크와 대비 영상. thr=40: explainer 자막 페이드인 첫 프레임(불투명도 0.4, 대비 ~60)도 잡히게.
    polarity: dark=밝은 배경 위 어두운 글자(blackhat), light=밝은 글자(tophat), auto=띠 중앙 밝기로 고름.
    둘을 합치면 어두운 획 사이 좁은 배경 틈까지 tophat 에 잡혀 글자색이 배경색으로 나왔다 (T0006 첫 실행)."""
    y = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if polarity == "auto":
        polarity = "dark" if np.median(y) > 128 else "light"
    c = cv2.morphologyEx(y, cv2.MORPH_BLACKHAT if polarity == "dark" else cv2.MORPH_TOPHAT, K)
    m = c >= thr
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    keep = np.zeros(n, bool)
    H, W = m.shape
    for i in range(1, n):
        w, h, a = st[i, 2], st[i, 3], st[i, 4]
        keep[i] = a >= 4 and w <= W * 0.5 and h <= max(12, H * 0.9)  # 화면 가로 절반 넘는 선·테두리는 글자가 아님
    return keep[lab], c


def bbox(m):
    ys, xs = np.where(m)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(ys) else None


def lines(m, gap=4):
    """행 투영으로 글자 줄 [(y0,y1)]. 줄 사이 빈 행이 gap 이하면 같은 줄(받침·점 분리 방지)."""
    rows = np.flatnonzero(m.sum(1) > 0)
    if not len(rows):
        return []
    out, s = [], rows[0]
    for a, b in zip(rows[:-1], rows[1:]):
        if b - a > gap + 1:
            out.append((int(s), int(a))); s = b
    out.append((int(s), int(rows[-1])))
    return [l for l in out if l[1] - l[0] >= 5]


def colors(rgb, m, c, k=2):
    """글자 색: 대비 상위 획 픽셀(가장자리 안티앨리어싱 제외)을 k-means. [(hex, 비율)] 비율 큰 순."""
    px = rgb[m & (c >= np.percentile(c[m], 50))].astype(np.float32)
    if len(px) < k:
        return []
    _, lab, cen = cv2.kmeans(px, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(lab.ravel(), minlength=k) / len(lab)
    return sorted([("#%02X%02X%02X" % tuple(int(v) for v in cen[i]), round(float(share[i]), 3)) for i in range(k)], key=lambda x: -x[1])


def ocr(crops_dir):
    ps = Path(__file__).with_name("ocr_win.ps1")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps), str(crops_dir)],
                       capture_output=True, encoding="utf-8")
    if r.returncode:
        print("OCR 실패:", r.stderr[-300:], file=sys.stderr)
        return {}
    return {j["file"]: j for j in map(json.loads, filter(None, r.stdout.splitlines()))}


def run(video, band=(0.0, 1.0), do_ocr=True, iou_cut=0.5, min_frames=3, polarity="auto"):
    meta = probe(video)
    W, H, fps = meta["width"], meta["height"], meta["fps"]
    yo, ye = int(H * band[0]), int(H * band[1])
    hb = ye - yo
    d = out_dir(video)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"crop={W}:{hb}:0:{yo}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = W * hb * 3
    rows, segs, cur, prev, k = [], [], None, None, 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        rgb = np.frombuffer(b, np.uint8).reshape(hb, W, 3)
        m, c = glyph_mask(rgb, polarity=polarity)
        bb = bbox(m) if m.sum() >= 60 else None
        if bb:
            sig = m  # 팽창 없이: 같은 자막 IoU 0.93~1.0, 교체 0.12~0.18 (explainer 정답 렌더 실측). 팽창하면 교체를 못 잡았다
            iou = (sig & prev).sum() / max(1, (sig | prev).sum()) if prev is not None else 0.0
            if cur is None or iou < iou_cut:
                if cur:
                    segs.append(cur)
                cur = {"f0": k, "f1": k, "bbs": [], "best": None}
            cur["f1"] = k
            cur["bbs"].append(bb)
            cnt = int(m.sum())
            if cur["best"] is None or cnt > cur["best"][0]:  # 페이드 끝난(획이 제일 많은) 프레임을 대표로
                cur["best"] = (cnt, rgb.copy(), m, c)
            prev = sig
            rows.append((k, bb[0], bb[1] + yo, bb[2], bb[3] + yo, cnt))
        else:
            if cur:
                segs.append(cur)
            cur, prev = None, None
        k += 1
    p.wait()
    if cur:
        segs.append(cur)
    segs = [s for s in segs if s["f1"] - s["f0"] + 1 >= min_frames]  # 1~2프레임짜리 = 전환 중 잔상
    cdir = d / "captions_crops"
    cdir.mkdir(exist_ok=True)
    for old in cdir.glob("*.png"):
        old.unlink()
    out = []
    for i, s in enumerate(segs):
        _, rgb, m, c = s["best"]
        bb = np.median(np.array(s["bbs"]), 0).round().astype(int)  # 프레임별 bbox 중앙값 (페이드 첫 프레임 영향 제거)
        ls = lines(m)
        x0, y0, x1, y1 = (int(v) for v in bb)
        # OCR 입력 = 획 대비 영상(흰 바탕 검은 글자). 원본 crop 은 아래 장면 그림이 섞여 16개 중 1개가 깨졌다 (T0006)
        crop = 255 - np.clip(c[max(0, y0 - 12):y1 + 13, max(0, x0 - 16):x1 + 17].astype(int) * 2, 0, 255).astype(np.uint8)
        crop = cv2.cvtColor(crop, cv2.COLOR_GRAY2RGB)
        # OCR 정확도: 작은 글자는 2배 확대, 여백 흰/검 패딩
        crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC) if y1 - y0 < 80 else crop
        # cv2.imwrite 는 한글 경로(C:/Users/<사용자>)에서 조용히 실패한다 → imencode 후 직접 쓴다
        (cdir / f"{i:04d}.png").write_bytes(cv2.imencode(".png", cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))[1].tobytes())
        lh = int(np.median([b - a + 1 for a, b in ls])) if ls else y1 - y0 + 1
        out.append({"i": i, "f0": s["f0"], "f1": s["f1"], "t0": round(s["f0"] / fps, 3), "t1": round((s["f1"] + 1) / fps, 3),
                    "frames": s["f1"] - s["f0"] + 1, "bbox": [x0, y0 + yo, x1, y1 + yo],
                    "lines": len(ls), "line_h": lh, "line_h_ratio": round(lh / H, 4),
                    "cx_ratio": round((x0 + x1) / 2 / W, 3), "width_ratio": round((x1 - x0 + 1) / W, 3),
                    "colors": colors(rgb, m, c)})
    if do_ocr and out:
        res = ocr(cdir)
        for s in out:
            s["text"] = res.get(f"{s['i']:04d}.png", {}).get("text")
    np.savetxt(d / "captions_frames.csv", np.array(rows) if rows else np.zeros((0, 6)), delimiter=",",
               header="frame,x0,y0,x1,y1,glyph_px", fmt="%d", comments="")
    return save(d, "captions.json", {"video": meta["file"], "fps": fps, "frame": [W, H], "band": list(band),
                                     "method": "%s 21px, thr 40, IoU cut %.2f" % (polarity, iou_cut), "segments": out})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--band", default="0,1"); ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--polarity", default="auto", choices=["auto", "dark", "light"])
    a = ap.parse_args()
    r = run(a.video, tuple(map(float, a.band.split(","))), not a.no_ocr, polarity=a.polarity)
    for s in r["segments"]:
        print(s["f0"], s["f1"], s["bbox"], s["line_h"], s["colors"][:1], s.get("text"))
