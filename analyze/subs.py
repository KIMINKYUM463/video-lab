"""자막(밝은 글자 + 어두운 테두리/그림자) 측정. OCR 없이 픽셀로 잰다.

python analyze/subs.py <영상> [--fps 6] [--y0 0.6]
→ ../lab-work/<이름>/subs.json, subs_frames.csv, subs_crops/ (자막 구간마다 대표 crop 1장)

측정: 자막 구간(등장~퇴장 시각), 글자 영역 bbox(px), 글자 높이(줄 높이), 줄 수, 중심 x, 하단 여백,
글자색(RGB 중앙값, color=white|yellow|red|sky — 화자 구분·강조 단서), 글자 바로 바깥 1~3px 밝기(테두리/그림자 유무), 배경 박스 유무.
색 글씨가 같은 자리·같은 모양으로 오래 나오면(이름표·배너·화면 속 간판) 자막이 아니라고 보고 버린다 (T0053).
한계: 샘플링 fps 만큼 시간 오차(기본 1/6s). 초록·분홍 등 다른 색과 색 박스 위 검은 글자는 못 잡는다.
한 프레임에 흰·노랑이 같이 있으면 아래쪽 줄 묶음 하나의 중앙값 색 하나로만 기록된다. 빨강·하늘은 흰·노랑이 없는 프레임에서만 기록한다
(흰 자막 속 빨간 강조 단어가 구간을 쪼개지 않게). 움직이는 물건의 노란 글씨와 흰 고정 글씨는 거르지 못한다.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2

sys.path.insert(0, str(Path(__file__).parent))
from vlab import probe, out_dir


def is_yellow(r, g, b):
    """노란 글자(진행자 자막 등): R·G 높고 B 낮음. 순노랑(255,220,0)~연노랑(255,240,120) 범위 (T0025)."""
    r, g, b = (np.asarray(v, np.int16) for v in (r, g, b))
    return (r >= 190) & (g >= 150) & (b <= 140) & (r - b >= 90) & (g - b >= 60)


def is_red(r, g, b):
    r, g, b = (np.asarray(v, np.int16) for v in (r, g, b))
    return (r >= 170) & (g <= 90) & (b <= 90)


def is_sky(r, g, b):
    """하늘색~청록(70,200,255 / 60,220,210). 진한 파랑은 뺀다."""
    r, g, b = (np.asarray(v, np.int16) for v in (r, g, b))
    return (b >= 180) & (g >= 140) & (r <= 150) & (b - r >= 80) & (g - b <= 50)


def color_of(med):
    """자막 글자 중앙값 RGB → 'white' | 'yellow' | 'red' | 'sky' | None. 색은 화자 구분 단서(채널마다 뜻이 다름, 예: 출연자 흰/진행자 노랑)."""
    r, g, b = (int(v) for v in med)
    if min(r, g, b) >= 225 and max(r, g, b) - min(r, g, b) <= 40 and (r + g + b) / 3 >= 238:
        return "white"
    return next((c for c, f in (("yellow", is_yellow), ("red", is_red), ("sky", is_sky)) if f(r, g, b)), None)


def text_masks(rgb):
    """색별 글자 마스크 {'white':…, 'yellow':…, 'red':…, 'sky':…}. 색을 섞어 한 마스크로 만들면 배경의 노란 포장지 가장자리가
    흰 자막 줄 묶음에 붙어 bbox·구간이 쪼개졌다 (oqn 166~169s, T0025)."""
    ch = cv2.split(rgb)  # numpy max/min(축 2) 는 1080p 에서 8배쯤 느려 cv2 로 채널끼리 비교한다
    hi, lo = cv2.max(cv2.max(*ch[:2]), ch[2]), cv2.min(cv2.min(*ch[:2]), ch[2])
    total = ch[0].astype(np.uint16) + ch[1] + ch[2]
    k = np.ones((7, 7), np.uint8)
    dark_near = cv2.erode((total // 3).astype(np.uint8), k) < 140
    # 빨강은 평균 밝기가 85라 dark_near 가 늘 참 → 검은 테두리(모든 채널 어두움)나 흰 테두리가 3px 안에 있어야 글자로 본다
    outline = (cv2.erode(hi, k) < 100) | (cv2.dilate(lo, k) >= 200)
    return {"white": _blobs(rgb, (total >= 705) & (hi - lo <= 40) & dark_near),
            "yellow": _blobs(rgb, is_yellow(*ch) & dark_near),
            "red": _blobs(rgb, is_red(*ch) & outline), "sky": _blobs(rgb, is_sky(*ch) & outline)}


def _blobs(rgb, m):
    """글자 픽셀: 흰색(아주 밝고 >=235 무채색) 또는 노란색이며, 3px 안에 확실히 어두운 픽셀이 있는 것 = 글자 가장자리 대비.
    235 미만(밝은 회색 옷·벽 224 등)을 받으면 그 가장자리가 글자와 붙어 큰 덩어리로 묶여 자막째 버려진다 (test_subs 재현)."""
    if not m.any():
        return m
    # 글자 획 단위로 묶어 너무 큰 덩어리(밝은 배경·하늘)는 버린다
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)), 8)
    keep = np.zeros(n, bool)
    h = rgb.shape[0]
    for i in range(1, n):
        x, yy, w, hh, a = st[i]
        keep[i] = 6 <= hh <= h * 0.25 and w <= rgb.shape[1] * 0.5 and a >= 15
    return keep[lab] & m


def lines_of(mask, min_px=40):
    rows = mask.sum(1)
    on = rows >= max(3, rows.max() * 0.08) if rows.max() else rows > 0
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and (on[j + 1] or (j + 3 < len(on) and on[j + 2:j + 4].any())):
                j += 1
            if mask[i:j + 1].sum() >= min_px and j - i >= 6:
                out.append((i, j))
            i = j + 1
        else:
            i += 1
    return out


def pick(rs):
    """한 프레임의 색별 후보 중 하나. 흰·노랑이 먼저, 가장 아래(자막은 하단) 것, 같으면 글자 픽셀이 많은 쪽."""
    if not rs:
        return None
    top = max([r for r in rs if r["color"] in ("white", "yellow")] or rs, key=lambda r: (r["y1"], r["px"]))
    if top["color"] == "white":  # 흰 테두리를 두른 색 글자는 테두리가 흰 글자로 잡힌다: 네 변이 거의 같으면 안쪽 색이 글자색이다
        tol = max(6, 0.2 * top["line_h"])
        return next((r for r in rs if r["color"] != "white" and
                     all(abs(r[c] - top[c]) <= tol for c in ("x0", "x1", "y0", "y1"))), top)
    return top


def _same(a, b):
    """같은 글자가 같은 자리에 있나 (세로 6px, 글자 모양 IoU 0.55)."""
    return a["color"] == b["color"] and abs(a["y1"] - b["y1"]) <= 6 and \
        (a["sig"] & b["sig"]).sum() / max(1, (a["sig"] | b["sig"]).sum()) >= 0.55


def segments(frames, fps):
    """[(k, 후보 또는 None)] (k 순서) → 같은 자막이 이어진 구간."""
    segs, cur = [], None
    for k, r in frames:
        t = k / fps
        if r and cur and _same(cur, r):
            cur["t1"] = t + 1 / fps
            cur["n"] += 1
            continue
        if cur:
            segs.append(cur)
        cur = {"t0": t, "t1": t + 1 / fps, "n": 1, **r} if r else None
    return segs + [cur] if cur else segs


# 376편 노란 구간 눈 확인: 실제 노란 자막은 길어야 7.5초, 이름표·배너·썸네일 글씨는 한 번에 9.0~46.8초이거나 되풀이됐다
STATIC_S, STATIC_RUN = 9.0, 3.0
# 같은 위치(±8px) crop 쌍 실측: 고정 글씨 115쌍 IoU 하위 1% 0.63, 나머지 노란 자막 1,071쌍 95% 가 0.20 이하 (2026-12-16)
STATIC_IOU = 0.6


def drop_static(cands, fps):
    """색 글씨가 영상 전체에서 같은 자리·모양으로 STATIC_S 초 이상이면 후보에서 뺀다. 프레임 선택 전에 빼야
    이름표 옆 흰 자막이 살아난다. '네' 같은 짧은 노란 대답이 되풀이된 것은 남기려고 한 번은 STATIC_RUN 초 이상 이어져야 한다."""
    for color in ("yellow", "red", "sky"):
        segs = segments([(k, next((r for r in rs if r["color"] == color), None)) for k, rs in enumerate(cands)], fps)
        if not segs:
            continue
        S = np.array([s["sig"].ravel() for s in segs], np.float32)
        inter = S @ S.T
        size = S.sum(1)
        box = np.array([[s[c] for c in ("x0", "x1", "y0", "y1")] for s in segs])
        dur = np.array([s["n"] / fps for s in segs])
        for i, s in enumerate(segs):
            same = (inter[i] / np.maximum(1, size[i] + size - inter[i]) >= STATIC_IOU) & (np.abs(box - box[i]).max(1) <= 8)
            if dur[same].sum() >= STATIC_S and dur[same].max() >= STATIC_RUN:
                k0 = round(s["t0"] * fps)
                for k in range(k0, k0 + s["n"]):
                    cands[k] = [r for r in cands[k] if r["color"] != color]


def glyphlike(band, line_h):
    """빨강·하늘은 물건·버튼·로고가 많다: 획 덩어리가 3개 이상이고 가로가 길어야 글자로 본다."""
    n, _, st, _ = cv2.connectedComponentsWithStats(band.astype(np.uint8), 8)
    xs = np.where(band.any(0))[0]
    w = xs.max() - xs.min() + 1
    return (st[1:, 3] >= 0.3 * line_h).sum() >= 3 and w >= 1.8 * line_h and band[:, xs.min():xs.max() + 1].mean() <= 0.6


def _measure(rgb, m, y_off):
    ls = lines_of(m)
    if not ls:
        return None
    # 가장 아래쪽 줄 묶음(자막은 하단)만: 줄 간격이 줄 높이 2배 넘게 떨어진 위쪽 덩어리는 버림
    ls = ls[::-1]
    group = [ls[0]]
    for a, b in ls[1:]:
        if group[-1][0] - b <= 2 * (group[-1][1] - group[-1][0]):
            group.append((a, b))
        else:
            break
    y0, y1 = min(a for a, _ in group), max(b for _, b in group)
    band = m[y0:y1 + 1]
    cols = np.where(band.any(0))[0]
    x0, x1 = int(cols.min()), int(cols.max())
    glyph = rgb[y0:y1 + 1][band]
    gy = rgb.mean(2)
    ring = cv2.dilate(band.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~band
    far = cv2.dilate(band.astype(np.uint8), np.ones((17, 17), np.uint8)).astype(bool) & ~cv2.dilate(band.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    box = gy[max(0, y0 - 12):y1 + 13, max(0, x0 - 20):x1 + 21]
    rg = float(gy[y0:y1 + 1][ring].mean()) if ring.any() else 255
    # 회색 옷·밝은 배경 오검출 방지: 자막 글자는 순백(>=238)이나 노랑이고 바로 바깥이 확실히 어둡다 (김작가 회색 맨투맨 223, 주변 190)
    gl = float(np.median(glyph.mean(1)))
    med = np.median(glyph, 0)
    color = color_of(med)
    # 노랑(255,220,0)은 RGB 평균이 158 이라 흰색 문턱(238) 대신 색 판정 + 테두리 대비로 거른다
    contrast = gl - rg
    if color in ("red", "sky") and ring.any():  # 검은 테두리면 가장 밝은 채널이, 흰 테두리면 가장 어두운 채널이 크게 다르다
        c = rgb[y0:y1 + 1].astype(int)
        contrast = max(np.median(glyph.max(1)) - c.max(2)[ring].mean(), c.min(2)[ring].mean() - np.median(glyph.min(1)))
        if not glyphlike(band, np.median([b - a + 1 for a, b in group])):
            return None
    if color is None or contrast < 60:  # 절대값(rg>150)으로 자르면 김작가 질문 자막(253 vs 166)까지 버려졌다
        return None
    return {"y0": y0 + y_off, "y1": y1 + y_off, "x0": x0, "x1": x1, "lines": len(group),
            "line_h": int(np.median([b - a + 1 for a, b in group])),
            "rgb": [int(v) for v in med], "color": color,
            "ring_luma": round(float(gy[y0:y1 + 1][ring].mean()), 1) if ring.any() else None,
            "far_luma": round(float(gy[y0:y1 + 1][far].mean()), 1) if far.any() else None,
            "box_luma_std": round(float(box.std()), 1), "px": int(band.sum()),
            "sig": cv2.resize(band.astype(np.uint8) * 255, (256, 16), interpolation=cv2.INTER_AREA) > 40}


def run(video, fps=6, y0=0.6):
    meta = probe(video)
    W, H = meta["width"], meta["height"]
    yo = int(H * y0)
    hb = H - yo
    d = out_dir(video)
    (d / "subs_crops").mkdir(exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps},crop={W}:{hb}:0:{yo}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = W * hb * 3
    cands = []
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        rgb = np.frombuffer(b, np.uint8).reshape(hb, W, 3)
        cands.append([r for r in (_measure(rgb, m, yo) for m in text_masks(rgb).values()) if r])
    p.wait()
    drop_static(cands, fps)
    picked = [(k, pick(rs)) for k, rs in enumerate(cands)]
    rows = [(k, k / fps, r["x0"], r["x1"], r["y0"], r["y1"], r["line_h"], r["lines"]) for k, r in picked if r]
    segs = segments(picked, fps)
    # 1샘플짜리는 잡음. 줄 높이가 화면 2% 미만(1080p에서 22px 미만)인 얇은 띠도 버린다 (김작가 339s·1213s 오검출 6건 육안 확인)
    segs = [s for s in segs if s["n"] >= 2 and s["line_h"] >= 0.02 * H]
    for s in segs[::10]:
        # 고정 글씨를 거른 뒤에야 구간이 정해지므로 대표 crop 은 다시 찾아 뽑는다. 첫 샘플은 바뀌는 순간일 수 있어 다음 샘플을 쓴다
        y = max(yo, s["y0"] - 20)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['t0'] + 1 / fps:.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"crop={W}:{min(H, s['y1'] + 20) - y}:0:{y}", str(d / "subs_crops" / f"{s['t0']:08.2f}.png")])
    for s in segs:
        s.pop("sig"), s.pop("px")
        s["dur"] = round(s["t1"] - s["t0"], 3)
        s["cx_ratio"] = round((s["x0"] + s["x1"]) / 2 / W, 3)
        s["bottom_margin_ratio"] = round((H - s["y1"]) / H, 3)
        s["line_h_ratio"] = round(s["line_h"] / H, 4)
        s["width_ratio"] = round((s["x1"] - s["x0"]) / W, 3)
    np.savetxt(d / "subs_frames.csv", np.array(rows) if rows else np.zeros((0, 8)), delimiter=",",
               header="sample,t,x0,x1,y0,y1,line_h,lines", fmt="%.3f", comments="")
    A = lambda k: np.array([s[k] for s in segs], float)
    summ = {}
    if segs:
        q = lambda a: [round(float(v), 4) for v in np.percentile(a, [10, 50, 90])]
        summ = {"segments": len(segs), "coverage_ratio": round(sum(s["dur"] for s in segs) / meta["duration_s"], 3),
                "dur_s_p10_50_90": q(A("dur")), "line_h_px_p10_50_90": q(A("line_h")), "line_h_ratio_median": float(np.median(A("line_h_ratio"))),
                "cx_ratio_p10_50_90": q(A("cx_ratio")), "bottom_margin_ratio_p10_50_90": q(A("bottom_margin_ratio")),
                "width_ratio_p10_50_90": q(A("width_ratio")), "lines_share": {str(i): round(float((A("lines") == i).mean()), 3) for i in (1, 2, 3)},
                "rgb_median": [int(v) for v in np.median(np.array([s["rgb"] for s in segs]), 0)],
                "ring_luma_median": float(np.nanmedian([s["ring_luma"] or np.nan for s in segs])),
                "far_luma_median": float(np.nanmedian([s["far_luma"] or np.nan for s in segs])),
                "by_color": {c: {"segments": sum(s["color"] == c for s in segs),
                                 "coverage_ratio": round(sum(s["dur"] for s in segs if s["color"] == c) / meta["duration_s"], 3)}
                             for c in sorted({s["color"] for s in segs})}}
    res = {"video": meta["file"], "fps_sampled": fps, "band_y0_ratio": y0, "frame": [W, H], "summary": summ, "segments": segs}
    (d / "subs.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--fps", type=float, default=6); ap.add_argument("--y0", type=float, default=0.6)
    a = ap.parse_args()
    print(json.dumps(run(a.video, a.fps, a.y0)["summary"], ensure_ascii=False, indent=1))
