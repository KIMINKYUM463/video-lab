"""callout 상자가 화면 녹화의 스크롤·이동을 따라가게: 상자 영역을 t0 프레임에서 떠서 t0~t1 동안 위치를 찾아 track 을 넣는다.

python analyze/track_callouts.py <props.json> <public 폴더> [--fps 15] [--min 0.6] [--out 새props.json]
→ callout 마다 "track": [{"t": 합성 시각, "dx": 원본 px, "dy": 원본 px}, ...]  (t0 기준 이동량, 바뀐 시각만)
   대상을 놓치면(일치도 < --min, 또는 상자가 녹화 밖으로 나감) 그 시각에 t1 을 끝내고 "trackLost" 에 원래 t1 을 남기고 경고한다.

방법: OpenCV matchTemplate(TM_CCOEFF_NORMED, 회색조). 템플릿은 t0 프레임 하나로 고정한다(매번 갱신하면 조금씩 밀린다).
찾는 범위는 직전 위치 둘레 가로 ±120, 세로 ±320px(15fps 에서 한 번에 320px 넘는 스크롤은 놓침 → 놓친 것으로 끝냄).
한계: 버튼이 눌려 색이 크게 바뀌면 일치도가 떨어질 수 있다(정규화 상관이라 밝기·대비 변화는 어느 정도 견딤).
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2

SX, SY = 120, 320


def frames(path, ss, dur, fps, W, H):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", str(path), "-vf", f"fps={fps},scale={W}:{H},format=gray",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n = W * H
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W)
    p.wait()


def track(frs, box, fps, t0, min_score):
    """frs: t0 부터의 회색조 프레임. 반환 (track, 놓친 시각 또는 None, 최저 일치도)"""
    x, y, w, h = box
    out, tpl, px, py, low = [], None, x, y, 1.0
    for i, g in enumerate(frs):
        H, W = g.shape
        if tpl is None:
            tpl = g[y:y + h, x:x + w].copy()
            out.append({"t": round(t0, 3), "dx": 0, "dy": 0})
            continue
        t = t0 + i / fps
        x0, y0 = max(0, px - SX), max(0, py - SY)
        x1, y1 = min(W, px + w + SX), min(H, py + h + SY)
        if x1 - x0 < w or y1 - y0 < h:
            return out, t, low
        r = cv2.matchTemplate(g[y0:y1, x0:x1], tpl, cv2.TM_CCOEFF_NORMED)
        _, s, _, (mx, my) = cv2.minMaxLoc(r)
        low = min(low, s)
        nx, ny = x0 + mx, y0 + my
        # 찾는 범위 가장자리에 붙으면 범위 밖으로 나간 것(녹화 밖 포함)으로 본다
        edge = (my == 0 and y0 > 0) or (my == y1 - y0 - h and y1 < H) or ny <= 0 or ny + h >= H
        if s < min_score or edge:
            return out, t, low
        if (nx - x, ny - y) != (out[-1]["dx"], out[-1]["dy"]):
            pt = round(t - 1 / fps, 3)  # 멈춰 있던 마지막 표본도 넣는다: Guide 가 점 사이를 직선으로 이으므로, 없으면 멈춘 동안에도 미리 움직인다
            if out[-1]["t"] < pt:
                out.append({"t": pt, "dx": int(px - x), "dy": int(py - y)})
            out.append({"t": round(t, 3), "dx": int(nx - x), "dy": int(ny - y)})
        px, py = nx, ny
    return out, None, low


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("props"); ap.add_argument("public"); ap.add_argument("--fps", type=float, default=15); ap.add_argument("--min", type=float, default=0.6); ap.add_argument("--out")
    a = ap.parse_args()
    props = json.loads(Path(a.props).read_text(encoding="utf-8"))
    W, H = props["width"], props["height"]
    for e in props["events"]:
        if e.get("type") != "callout":
            continue
        e.pop("track", None)
        if "trackLost" in e:  # 다시 돌리면 원래 끝 시각부터
            e["t1"] = e.pop("trackLost")
        c = next((c for c in props["clips"] if c["start"] <= e["t0"] < c["start"] + c["dur"]), None)
        if not c:
            sys.exit(f"callout \"{e['text']}\": t0 {e['t0']} 에 해당하는 클립이 없습니다")
        ss = c["srcStart"] + e["t0"] - c["start"]
        tr, lost, low = track(frames(Path(a.public) / c["src"], ss, e["t1"] - e["t0"], a.fps, W, H), [e["x"], e["y"], e["w"], e["h"]], a.fps, e["t0"], a.min)
        e["track"] = tr
        msg = f"callout \"{e['text']}\": 이동 {len(tr) - 1}번, 최저 일치도 {low:.2f}"
        if lost is not None:
            e["trackLost"], e["t1"] = e["t1"], round(lost, 3)
            msg += f"  경고: {lost:.2f}초에 대상을 놓쳐 거기서 끝냄(원래 {e['trackLost']})"
        print(msg)
    Path(a.out or a.props).write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
