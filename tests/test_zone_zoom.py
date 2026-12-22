"""engine/zone_zoom.py 자기검증. python tests/test_zone_zoom.py"""
import copy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from zone_zoom import SAFE, TOP_S, add_zones, cam_at, crop_at, face_rect, hits, on_screen, on_screen_win, win_rect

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
# 창(win) 편집: cams 는 그대로, crops 에 넣고 창/전체 상태(full)는 유지 (12-17 본론: 창 x140 y14 w1640, full=0 / 12-23 시연: full=1)
for win, full in (({"x": 140, "y": 14, "w": 1640}, 0), ({"x": 480, "y": 58, "w": 1400}, 1), ({"x": 140, "y": 14, "w": 1640, "ar": 0.5}, 0)):
    W = {**P, "style": "body", "clips": [{"src": "s.mp4", "srcStart": 0, "start": 0, "dur": 60}], "win": win,
         "crops": [{"t": 0, "x": 0, "y": 0, "w": 1920, "d": 0, "full": full}, {"t": 5, "x": 240, "y": 190, "w": 1330, "d": .4, "full": full}, {"t": 50, "x": 0, "y": 0, "w": 1920, "d": 0, "full": full}]}
    ow, nw = add_zones(W, G); cr = ow["crops"]
    assert ow["cams"] == W["cams"] and [k["t"] for k in cr] == sorted(k["t"] for k in cr) and cr[:2] == W["crops"][:2] and cr[-1] == W["crops"][-1]
    assert crop_at(cr, 11.9) == (0, 0, 1920, full) and crop_at(cr, 35) == crop_at(W["crops"], 35)       # 먼저 전체, 끝나면 원래 자리
    R = win_rect(win, full)
    for z, t in zip(Z, (15.9, 20.9, 29.9)):
        c = crop_at(cr, t); b = on_screen_win(z, c, win); k = R[2] / c[2]
        assert c[3] == full and 0 <= c[0] <= 1920 - c[2] + 1e-6 and 0 <= c[1] and k <= TOP_S + 1e-3, (win, z, c)
        assert b[0] >= max(R[0], SAFE[0]) - 1 and b[1] >= max(R[1], SAFE[1]) - 1 and b[2] <= min(R[0] + R[2], SAFE[2]) + 1 and b[3] <= min(R[1] + R[3], 930) + 1, (win, z, c, b)
    assert not nw, nw
    assert crop_at(cr, 15.9)[2] < 1920 / 1.15                                                          # 실제로 확대됨
Wf = {**W, "clips": P["clips"]}                                                                        # 얼굴 원이 있으면 피한다
for z, t in zip(Z, (15.9, 20.9, 29.9)):
    assert not hits(on_screen_win(z, crop_at(add_zones(Wf, G)[0]["crops"], t), Wf["win"]), face_rect(Wf))
assert bad({**W, "win": {"x": 1}}, G)
print("test_zone_zoom OK")
