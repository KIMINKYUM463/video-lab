"""화면 녹화 구역별 확대: 전체 화면을 먼저 보여 주고, 말하는 구역으로 확대한 뒤 다음 구역으로 옆으로 밀어 간다 (docs/EFFECTS.md).
편집 프로그램에 이미 있는 cams 로 바꿔 주므로 새로 설치할 것이 없다. 원본 props 는 그대로 두고 -o 에 새로 쓴다.

python engine/zone_zoom.py props.json zones.json -o 새_props.json
  zones.json : {"t0": 60, "t1": 100, "items": [{"t": 74.5, "x": 80, "y": 300, "w": 700, "h": 400}, ...]}   여러 묶음이면 목록
  t0~t1 = 구역 설명이 이어지는 동안(props 초). t = 그 구역을 말하기 시작하는 시각. x·y·w·h = 원본 녹화 1920x1080 기준 px
build 에서: from zone_zoom import add_zones; props, notes = add_zones(props, zones)
창(win) 편집이면 cams 대신 crops 에 넣는다 ({t,d,x,y,w,full}, 편집기 winAt 과 같은 식). 그때의 full(창/전체 화면)은 그대로 둔다.
"""
import argparse, json, math, sys
from pathlib import Path

TOP_S = 2.2          # 이보다 크게 확대하면 1080p 녹화 글자가 뭉갠다
OVERVIEW_S = 1.5     # 전체 화면을 이만큼은 보여 준다
HOLD_S = 1.0         # 도착한 뒤 이만큼은 멈춰 있어야 읽는다
SAFE = (60, 110, 1860, 890)  # 왼쪽 위 로고와 아래 자막을 뺀 자리


def cam_at(cams, t):
    """Wings.tsx camAt 과 같은 계산 (easeIO 대신 끝값·처음값만 정확하면 되는 곳에 쓴다)."""
    s, x, y = 1.0, 960.0, 540.0
    for k in cams:
        if t < k["t"]:
            break
        q = min(1.0, (t - k["t"]) / k["d"]) if k.get("d", 0) > 0 else 1.0
        s, x, y = s + (k["s"] - s) * q, x + (k["x"] - x) * q, y + (k["y"] - y) * q
    return clamp(s, x, y)


def clamp(s, x, y):
    hx, hy = 960 / s, 540 / s
    return (s, min(1920 - hx, max(hx, x)), min(1080 - hy, max(hy, y))) if s >= 1 else (s, x, y)


def win_rect(win, full):
    """창 편집에서 영상이 보이는 화면 네모 (x, y, w, h). 편집기 WinLayer 와 같은 식: full=1 이면 화면 전체."""
    g = 1 - full
    w = 1920 + (win["w"] - 1920) * g
    return win["x"] * g, win["y"] * g, w, w * (9 / 16 + (win.get("ar", 9 / 16) - 9 / 16) * g)


def crop_at(crops, t):
    """편집기 winAt 과 같은 계산 (끝값·처음값만 정확, 이동 중은 직선). (x, y, w, full)"""
    c = (0.0, 0.0, 1920.0, 0.0)
    for k in crops:
        if t < k["t"]:
            break
        q = min(1.0, (t - k["t"]) / k["d"]) if k.get("d", 0) > 0 else 1.0
        to = (k.get("x", 0), k.get("y", 0), k.get("w", 1920), k.get("full", 0))
        c = tuple(a + (b - a) * q for a, b in zip(c, to))
    return c


def win_view(win, c):
    """창 편집 카메라 c=(x, y, w, full) → cams 와 같은 꼴 (화면 배율 k, 보이는 원본 네모 가운데 x, y) 와 화면 네모 R."""
    R = win_rect(win, c[3]); k = R[2] / c[2]
    return k, R


def on_screen_win(z, c, win):
    k, R = win_view(win, c)
    return (R[0] + (z["x"] - c[0]) * k, R[1] + (z["y"] - c[1]) * k, R[0] + (z["x"] + z["w"] - c[0]) * k, R[1] + (z["y"] + z["h"] - c[1]) * k)


def fit_win(z, face, win, full):
    """창 편집: 구역이 창 안(로고·자막 자리 빼고)에서 가장 크게 보이게 자르는 원본 네모 (x, y, w, full). 화면 배율은 TOP_S 까지."""
    R = win_rect(win, full)
    a = (max(R[0], SAFE[0]), max(R[1], SAFE[1]), min(R[0] + R[2], SAFE[2]), min(R[1] + R[3], SAFE[3]))
    rects = [a] if not face else [(a[0], a[1], min(a[2], face[0] - 20), a[3]), (a[0], a[1], a[2], min(a[3], face[1] - 16))]
    best = None
    for r in rects:
        k = max(R[2] / 1920, min(TOP_S, (r[2] - r[0]) / z["w"], (r[3] - r[1]) / z["h"]))
        w, h = R[2] / k, R[3] / k
        x = z["x"] + z["w"] / 2 - ((r[0] + r[2]) / 2 - R[0]) / k
        y = z["y"] + z["h"] / 2 - ((r[1] + r[3]) / 2 - R[1]) / k
        c = (min(max(0.0, x), 1920 - w), min(max(0.0, y), max(0.0, 1080 - h)), w, full)
        b = on_screen_win(z, c, win)
        bad = (["얼굴 원"] if face and hits(b, face) else []) + (["자막 자리"] if b[3] > 930 else []) + (["창 밖"] if b[0] < R[0] - 1 or b[2] > R[0] + R[2] + 1 or b[1] < R[1] - 1 or b[3] > R[1] + R[3] + 1 else [])
        key = (-len(bad), k)
        if best is None or key > best[0]:
            best = (key, c, bad)
    return best[1], best[2]


def on_screen(z, c):
    s, x, y = c
    return ((z["x"] - x) * s + 960, (z["y"] - y) * s + 540, (z["x"] + z["w"] - x) * s + 960, (z["y"] + z["h"] - y) * s + 540)


def hits(a, b):
    return a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1


def fit(z, face):
    """구역이 가장 크게 들어가면서 로고·자막·얼굴 원을 피하는 카메라. 반환 ((s, x, y), 가려진 것 목록)"""
    x0, y0, x1, y1 = SAFE
    rects = [SAFE] if not face else [(x0, y0, min(x1, face[0] - 20), y1), (x0, y0, x1, min(y1, face[1] - 16))]
    best = None
    for r in rects:
        s = max(1.0, min(TOP_S, (r[2] - r[0]) / z["w"], (r[3] - r[1]) / z["h"]))
        c = clamp(s, z["x"] + z["w"] / 2 - ((r[0] + r[2]) / 2 - 960) / s, z["y"] + z["h"] / 2 - ((r[1] + r[3]) / 2 - 540) / s)
        b = on_screen(z, c)
        bad = (["얼굴 원"] if face and hits(b, face) else []) + (["자막 자리"] if b[3] > 930 else [])
        key = (-len(bad), s)
        if best is None or key > best[0]:
            best = (key, c, bad)
    return best[1], best[2]


def face_rect(props):
    if props.get("style") != "body" or not any(c.get("face") for c in props["clips"]):
        return None
    x, y, d = props.get("faceBox") or (1738, 899, 376)
    return (x - d / 2, y - d / 2, x + d / 2, y + d / 2)


def add_zones(props, groups):
    """props 를 바꾸지 않고 새 props 와 확인할 점 목록을 돌려준다. 쓸 수 없는 입력이면 ValueError."""
    win = props.get("win")
    if win is not None and not all(isinstance(win.get(k), (int, float)) for k in ("x", "y", "w")):
        raise ValueError(f"창(win) 에 x·y·w 가 없습니다: {win}")
    lst = "crops" if win is not None else "cams"     # 창 편집은 편집기가 cams 대신 crops 를 쓴다
    cams, notes, face = sorted(props.get(lst) or [], key=lambda k: k["t"]), [], face_rect(props)
    if win is None:
        at, fitz, mag = cam_at, (lambda z, c0: fit(z, face)), (lambda c: c[0])
        pos = lambda c: (c[1], c[2], c[0])                                # 원본 가운데 x, y 와 화면 배율
        key = lambda t, c, d: {"t": t, "s": round(c[0], 3), "x": round(c[1], 1), "y": round(c[2], 1), "d": d}
    else:
        at, fitz, mag = crop_at, (lambda z, c0: fit_win(z, face, win, c0[3])), (lambda c: 1920 / c[2])
        pos = lambda c: (c[0] + c[2] / 2, c[1] + win_rect(win, c[3])[3] / win_view(win, c)[0] / 2, win_view(win, c)[0])
        key = lambda t, c, d: {"t": t, "x": round(c[0], 1), "y": round(c[1], 1), "w": round(c[2], 1), "d": d, "full": round(c[3], 3)}
    last = -math.inf
    for g in sorted([groups] if isinstance(groups, dict) else groups, key=lambda g: g["t0"]):
        t0, t1, items = g["t0"], g["t1"], g["items"]
        if not items or not 0 <= t0 < t1 <= props["dur"] + 1e-6 or t0 < last:
            raise ValueError(f"{t0}~{t1}: 구간이 비었거나 영상 밖이거나 앞 구간과 겹칩니다")
        last = t1
        for z in items:
            if z["w"] <= 0 or z["h"] <= 0 or z["x"] < 0 or z["y"] < 0 or z["x"] + z["w"] > 1920 or z["y"] + z["h"] > 1080:
                raise ValueError(f"{z['t']}초 구역이 1920x1080 화면 밖입니다: {z}")
        if items[0]["t"] < t0 + OVERVIEW_S:
            raise ValueError(f"{t0}초: 첫 구역 전에 전체 화면을 {OVERVIEW_S}초 이상 보여 주세요")
        src = {c["src"] for c in props["clips"] if c["start"] < t1 - 1e-6 and c["start"] + c["dur"] > t0 + 1e-6}
        if len(src) > 1:
            notes.append(f"{t0}~{t1}: 다른 영상이 섞여 있습니다({', '.join(sorted(src))}). 구역 좌표가 모두 맞는지 보세요")
        old = cams
        if win is None:
            cur, new = (1.0, 960.0, 540.0), [{"t": t0, "s": 1, "x": 960, "y": 540, "d": 0}]
        else:
            f0 = round(crop_at(old, t0)[3], 3)                          # 창/전체 화면 상태는 그대로
            cur = (0.0, 0.0, 1920.0, f0); new = [{"t": t0, "x": 0, "y": 0, "w": 1920, "d": 0, "full": f0}]
        for i, z in enumerate(items):
            c, bad = fitz(z, cur)
            # 멀리 갈수록 천천히: 화면에서 움직이는 거리 기준 0.5~1.0초
            (ax, ay, ak), (bx, by, bk) = pos(c), pos(cur)
            far = math.hypot(ax - bx, ay - by) * max(ak, bk)
            d = round(min(1.0, max(0.5, 0.4 + far / 2400)), 2)
            end = items[i + 1]["t"] if i + 1 < len(items) else t1
            if end - z["t"] < d + HOLD_S:
                raise ValueError(f"{z['t']}초 구역이 {end - z['t']:.2f}초뿐입니다. {d + HOLD_S:.2f}초 이상이어야 읽을 수 있습니다")
            if mag(c) < 1.15:
                notes.append(f"{z['t']}초 구역이 너무 커서 거의 확대되지 않습니다(x{mag(c):.2f})")
            if bad:
                notes.append(f"{z['t']}초 구역이 {'·'.join(bad)}에 가립니다. 구역을 줄이거나 옮기세요")
            new.append(key(z["t"], c, d))
            cur = c
        back = at([k for k in old if k["t"] <= t1], math.inf)  # 끝나면 원래 편집의 자리로 (움직이던 중이었으면 그 끝자리)
        after = [k for k in old if k["t"] >= t1]
        if not after or after[0]["t"] >= t1 + 0.7:
            new.append(key(t1, back, 0.7))
        elif after[0].get("d", 0) > 0:
            new.append(key(t1, back, 0))
            notes.append(f"{t1}초 바로 뒤에 다른 카메라 움직임이 있어 원래 자리로 바로 자릅니다")
        else:
            notes.append(f"{t1}초 뒤 {after[0]['t'] - t1:.2f}초에 컷이 있어 그때까지 마지막 구역에 머뭅니다")
        cams = [k for k in old if k["t"] < t0] + new + after
    return {**props, lst: cams}, notes


def main():
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("props"); ap.add_argument("zones"); ap.add_argument("-o", required=True)
    a = ap.parse_args()
    if Path(a.o).resolve() == Path(a.props).resolve():
        sys.exit("-o 는 원본과 다른 파일이어야 합니다")
    load = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))
    try:
        out, notes = add_zones(load(a.props), load(a.zones))
    except (ValueError, KeyError) as e:
        sys.exit(f"만들지 않았습니다: {e}")
    Path(a.o).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"저장: {a.o} (cams {len(out['cams'])}개)", *[f"확인: {n}" for n in notes], sep="\n")


if __name__ == "__main__":
    main()
