"""engine/zone_zoom.py 자기검증. python tests/test_zone_zoom.py"""
import copy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from zone_zoom import SAFE, add_zones, cam_at, face_rect, hits, on_screen

P = {"dur": 60, "style": "body", "clips": [{"src": "s.mp4", "face": "f.mp4", "srcStart": 0, "start": 0, "dur": 60}],
     "cams": [{"t": 0, "s": 1, "x": 960, "y": 540, "d": 0}, {"t": 5, "s": 1.3, "x": 700, "y": 500, "d": 0.5}, {"t": 20, "s": 1.5, "x": 900, "y": 500, "d": 0}, {"t": 50, "s": 1, "x": 960, "y": 540, "d": 0}]}
Z = [{"t": 12, "x": 100, "y": 150, "w": 600, "h": 350}, {"t": 16, "x": 1200, "y": 150, "w": 600, "h": 350}, {"t": 21, "x": 1250, "y": 650, "w": 400, "h": 250}]
G = {"t0": 10, "t1": 30, "items": Z}
before = copy.deepcopy(P)
out, notes = add_zones(P, G); cams = out["cams"]
assert P == before and [k["t"] for k in cams] == sorted(k["t"] for k in cams)
assert cams[:2] == P["cams"][:2] and cams[-1] == P["cams"][-1]        # 구간 밖은 그대로
assert not any(k["t"] == 20 for k in cams)                              # 구간 안 옛 움직임은 빠진다
assert cam_at(cams, 11.9) == (1, 960, 540)                              # 먼저 전체 화면
assert cam_at(cams, 35) == cam_at(P["cams"], 35)                        # 끝나면 원래 자리
face = face_rect(P)
for z, t in zip(Z, (15.9, 20.9, 29.9)):                                 # 구역이 다 보이고 얼굴 원·자막을 피한다
    c = cam_at(cams, t); b = on_screen(z, c)
    assert c[0] > 1.15 and b[0] >= 0 and b[1] >= 0 and b[2] <= 1920 and b[3] <= 930 and not hits(b, face), (z, c, b)
assert not notes, notes
assert any("얼굴 원" in n for n in add_zones(P, {**G, "items": [{"t": 12, "x": 1700, "y": 900, "w": 200, "h": 170}]})[1])   # 구석은 피할 수 없다 → 알린다
assert any("거의 확대" in n for n in add_zones({**P, "style": "intro"}, {**G, "items": [{"t": 12, "x": 0, "y": 0, "w": 1900, "h": 1000}]})[1])
def bad(props, g):
    try: add_zones(props, g)
    except ValueError: return True
assert bad(P, {**G, "items": [{**Z[0], "t": 10.5}]})                    # 전체 화면이 너무 짧음
assert bad(P, {**G, "items": [Z[0], {**Z[1], "t": 12.8}]})              # 구역이 너무 짧음
assert bad(P, {**G, "items": [{**Z[0], "w": 1900}]})                    # 화면 밖
assert bad(P, [G, {**G, "t0": 25, "t1": 40}])                           # 겹치는 구간
assert bad({**P, "win": {}}, G) and bad(P, {**G, "items": []}) and bad(P, {**G, "t1": 99})
near = {**P, "cams": P["cams"][:2] + [{"t": 30.3, "s": 1, "x": 960, "y": 540, "d": 0}]}
o, n = add_zones(near, G); assert o["cams"][-2]["t"] == 21 and any("컷이 있어" in x for x in n)
two, _ = add_zones(P, [G, {"t0": 32, "t1": 40, "items": [{**Z[0], "t": 34}]}]); assert cam_at(two["cams"], 45) == cam_at(P["cams"], 45)
mid = {**P, "cams": P["cams"][:2] + [{"t": 29.8, "s": 1.5, "x": 900, "y": 500, "d": 0.5}]}   # 끝날 때 원래 움직임이 진행 중
assert cam_at(add_zones(mid, G)[0]["cams"], 45) == cam_at(mid["cams"], 45)
print("test_zone_zoom OK")
