"""자막(밝은 글자 + 어두운 테두리/그림자) 측정. OCR 없이 픽셀로 잰다.

python analyze/subs.py <영상> [--fps 6] [--y0 0.6]
→ ../lab-work/<이름>/subs.json, subs_frames.csv, subs_crops/ (자막 구간마다 대표 crop 1장)

측정: 자막 구간(등장~퇴장 시각), 글자 영역 bbox(px), 글자 높이(줄 높이), 줄 수, 중심 x, 하단 여백,
글자색(RGB 중앙값, color=white|yellow — 화자 구분 단서), 글자 바로 바깥 1~3px 밝기(테두리/그림자 유무), 배경 박스 유무.
한계: 샘플링 fps 만큼 시간 오차(기본 1/6s). 흰·노란 글자만 잡는다(다른 색·박스 자막은 따로 연구).
한 프레임에 흰·노랑이 같이 있으면 아래쪽 줄 묶음 하나의 중앙값 색 하나로만 기록된다.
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


def color_of(med):
    """자막 글자 중앙값 RGB → 'white' | 'yellow' | None. 색은 화자 구분 단서(채널마다 뜻이 다름, 예: 출연자 흰/진행자 노랑)."""
    r, g, b = (int(v) for v in med)
    if min(r, g, b) >= 225 and max(r, g, b) - min(r, g, b) <= 40 and (r + g + b) / 3 >= 238:
        return "white"
    return "yellow" if is_yellow(r, g, b) else None


def text_masks(rgb):
    """색별 글자 마스크 {'white':…, 'yellow':…}. 색을 섞어 한 마스크로 만들면 배경의 노란 포장지 가장자리가
    흰 자막 줄 묶음에 붙어 bbox·구간이 쪼개졌다 (oqn 166~169s, T0025)."""
    y = rgb.mean(2)
    sat = rgb.max(2) - rgb.min(2)
    dark_near = cv2.erode(y.astype(np.uint8), np.ones((7, 7), np.uint8)) < 140
    return {"white": _blobs(rgb, (y >= 235) & (sat <= 40) & dark_near),
            "yellow": _blobs(rgb, is_yellow(rgb[..., 0], rgb[..., 1], rgb[..., 2]) & dark_near)}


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


def measure(rgb, y_off):
    """색별로 따로 재고, 통과한 것 중 가장 아래(자막은 하단) 것을 쓴다. 같으면 글자 픽셀이 많은 쪽."""
    rs = [r for r in (_measure(rgb, m, y_off) for m in text_masks(rgb).values()) if r]
    return max(rs, key=lambda r: (r["y1"], r["mask"].sum())) if rs else None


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
    if color is None or gl - rg < 60:  # 절대값(rg>150)으로 자르면 김작가 질문 자막(253 vs 166)까지 버려졌다
        return None
    return {"y0": y0 + y_off, "y1": y1 + y_off, "x0": x0, "x1": x1, "lines": len(group),
            "line_h": int(np.median([b - a + 1 for a, b in group])),
            "rgb": [int(v) for v in med], "color": color,
            "ring_luma": round(float(gy[y0:y1 + 1][ring].mean()), 1) if ring.any() else None,
            "far_luma": round(float(gy[y0:y1 + 1][far].mean()), 1) if far.any() else None,
            "box_luma_std": round(float(box.std()), 1), "mask": band}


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
    rows, segs, cur, k = [], [], None, 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        rgb = np.frombuffer(b, np.uint8).reshape(hb, W, 3)
        t = k / fps
        r = measure(rgb, yo)
        if r:
            mk = r.pop("mask")
            sig = cv2.resize(mk.astype(np.uint8) * 255, (256, 16), interpolation=cv2.INTER_AREA) > 40
            same = cur and cur["color"] == r["color"] and abs(cur["y1"] - r["y1"]) <= 6 and \
                (sig & cur["sig"]).sum() / max(1, (sig | cur["sig"]).sum()) >= 0.55
            if same:
                cur["t1"] = t + 1 / fps
                cur["n"] += 1
            else:
                if cur:
                    segs.append(cur)
                cur = {"t0": t, "t1": t + 1 / fps, "n": 1, "sig": sig, **r}
                if len(segs) % 10 == 0:
                    # cv2.imwrite 는 한글 경로에서 조용히 실패 → imencode (T0006 발견)
                    (d / "subs_crops" / f"{t:08.2f}.png").write_bytes(cv2.imencode(".png",
                        cv2.cvtColor(rgb[max(0, r["y0"] - yo - 20):r["y1"] - yo + 20], cv2.COLOR_RGB2BGR))[1].tobytes())
            rows.append((k, t, r["x0"], r["x1"], r["y0"], r["y1"], r["line_h"], r["lines"]))
        else:
            if cur:
                segs.append(cur)
            cur = None
        k += 1
    p.wait()
    if cur:
        segs.append(cur)
    # 1샘플짜리는 잡음. 줄 높이가 화면 2% 미만(1080p에서 22px 미만)인 얇은 띠도 버린다 (김작가 339s·1213s 오검출 6건 육안 확인)
    segs = [s for s in segs if s["n"] >= 2 and s["line_h"] >= 0.02 * H]
    for s in segs:
        s.pop("sig")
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
