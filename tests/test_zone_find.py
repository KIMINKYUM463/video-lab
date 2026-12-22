"""engine/zone_find.py 자기검증 (합성 프레임, ffmpeg·OCR 없이). python tests/test_zone_find.py"""
import sys
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import zone_find as z
from zone_zoom import add_zones

H, W = z.SH, z.SW
base = np.full((H, W), 235, np.uint8)
for y in range(40, 230, 24):                                   # 글자 줄 흉내
    cv2.rectangle(base, (300, y), (440, y + 8), 60, -1)
step1 = base.copy()
for y in (60, 80):                                             # 3초: 왼쪽 위에 새 칸 (입력·클릭)
    cv2.rectangle(step1, (60, y), (170, y + 8), 40, -1)
lit = (250, 150, 120, 60)                                      # 6초: 바깥만 어두워지는 강조 상자
spot = (step1.astype(np.int16) - 90).clip(0).astype(np.uint8)
spot[150:210, 250:370] = step1[150:210, 250:370]
other = np.full((H, W), 30, np.uint8); cv2.rectangle(other, (40, 40), (440, 230), 200, -1)   # 9초: 새 화면
fr = [base] * 15 + [step1] * 15 + [((step1.astype(np.int16) + spot) // 2).astype(np.uint8)] + [spot] * 14 + [other] * 20
fr = [f.copy() for f in fr]
cv2.rectangle(fr[40], (100, 200), (106, 210), 0, -1)           # 커서만 한 작은 깜빡임은 사건이 아니다
t0, t1 = 100.0, 100.0 + len(fr) / z.FPS
frac = [0.0] + [float((cv2.absdiff(z.blur(b), z.blur(a)) > 14).mean()) for a, b in zip(fr, fr[1:])]
track = [(round(t0 + i / z.FPS, 2), None) for i in range(len(fr))]
evs = z.events(frac, track, fr, t0)
kinds = [(e["kind"], e["t"]) for e in evs]
assert kinds == [("change", 103.0), ("spotlight", 106.0), ("screen", 109.0)], kinds
x, y, w, h = evs[1]["r"]
assert abs(x - lit[0]) <= 3 and abs(y - lit[1]) <= 3 and abs(w - lit[2]) <= 6 and abs(h - lit[3]) <= 6, evs[1]["r"]
x, y, w, h = evs[0]["r"]
assert x <= 62 and y <= 62 and x + w >= 168 and y + h >= 86 and w < 200, evs[0]["r"]

cands = z.score(z.find(evs, track, fr, None, t0, t1), t0, t1)
c_ch = [c for c in cands if "change" in c["why"]]; c_sp = [c for c in cands if "spotlight" in c["why"]]
assert len(c_ch) == 1 and len(c_sp) == 1, cands
assert c_sp[0]["conf"] > c_ch[0]["conf"]                       # 강조 상자가 단순 변화보다 확실
assert abs(c_sp[0]["x"] - lit[0] * 4) < 30 and abs(c_sp[0]["w"] - lit[2] * 4) < 50, c_sp

# 말한 시각이 화면 변화보다 앞서면 그 시각부터, 두 신호가 같은 자리면 확신이 오른다
c2 = z.score([dict(t=103.0, x=240, y=240, w=440, h=100, why=["change"]), dict(t=102.4, x=250, y=245, w=300, h=60, why=["speech"], said="감귤을")], t0, t1)
assert len(c2) == 1 and c2[0]["t"] == 102.4 and set(c2[0]["why"]) == {"change", "speech"} and c2[0]["conf"] > .5, c2

groups, review = z.plan(cands, t0, t1, [e["t"] for e in evs if e["kind"] == "screen"])
props = {"dur": 200, "style": "intro", "clips": [{"src": "s.mp4", "srcStart": 0, "start": 0, "dur": 200}], "cams": [{"t": 0, "s": 1, "x": 960, "y": 540, "d": 0}]}
out, notes = add_zones(props, groups)                          # zone_zoom 이 그대로 받는다 (시간 규칙 통과)
assert len(groups) + len(review) == len(cands) and groups, (groups, review)
for g in groups:
    assert g["items"][0]["t"] - g["t0"] >= 1.5 and g["t1"] - g["items"][0]["t"] >= z.need(g["items"][0])
assert all(r["review"] for r in review)
assert z.in_area([dict(t=1, x=0, y=0, w=100, h=50), dict(t=2, x=200, y=200, w=400, h=100)], (250, 150, 1000, 600)) == [dict(t=2, x=250, y=200, w=350, h=100)]
g2, r2 = z.plan([dict(t=110, x=300, y=300, w=500, h=300, conf=.6, why=["change"]), dict(t=111, x=900, y=300, w=500, h=300, conf=.9, why=["spotlight"])], 100, 130, [])
assert [g["items"][0]["t"] for g in g2] == [111] and "겹친다" in r2[0]["review"]     # 겹치면 확신 높은 쪽
g3, r3 = z.plan([dict(t=110, x=300, y=300, w=500, h=300, conf=.6, why=["change"])], 100, 130, [111.2])
assert not g3 and "화면이 바뀐다" in r3[0]["review"]                                      # 1.2초 뒤 화면 전환 → 확대할 틈 없음

assert z.plan([dict(t=110, x=300, y=300, w=500, h=300, conf=.6, why=["change"])], 100, 130, [(108.0, 109.2)])[0][0]["items"][0]["t"] == 110   # 기본: 전환 직후도 그대로
z.DELAY_MAX = 1.5
g5, r5 = z.plan([dict(t=110, x=300, y=300, w=500, h=300, conf=.6, why=["change"])], 100, 130, [(108.0, 109.2)])
zz = g5[0]["items"][0]; assert zz["t"] >= 109.2 + z.need(zz) - .01 and zz["delayed"] > 0, g5          # 전환 끝나고 0.8초 → 새 화면을 먼저 전체로, 늦춰 들어감
g6, r6 = z.plan([dict(t=110, x=300, y=300, w=500, h=300, conf=.6, why=["change"])], 100, 130, [(108.0, 109.2), (112.0, 112.5)])
assert not g6 and "화면 전환이" in r6[0]["review"]                                         # 늦추면 다음 전환까지 틈이 없다 → review
z.DELAY_MAX = 0.0
assert z.plan([dict(t=112, x=300, y=300, w=500, h=300, conf=.6, why=["change"])], 100, 130, [(108.0, 109.2)])[0]

# 말 = 화면 글자: 가리키는 곳이 하나일 때만
L = {"a.png": [("숙소 링크 넣기", 400, 300, 700, 340), ("제주 노연로", 400, 400, 600, 440), ("메종 글래드 제주", 400, 500, 700, 540)],
     "b.png": [("제주 숙소", 300, 300, 500, 340)], "c.png": [("제주 여행", 300, 600, 500, 640)], "d.png": [("저장", 900, 700, 980, 740)]}
S = [(100.0, "a.png"), (104.0, "b.png"), (106.0, "c.png"), (108.0, "d.png")]
bl = lambda i: []
sm = [np.zeros((H, W), np.uint8)] * 60
ws = [{"w": "링크를", "s": 101.0}, {"w": "제주", "s": 102.0}, {"w": "저장을", "s": 108.5}]
got = [m["said"] for m in z.match_words(ws, S, L, 100.0, 112.0, bl, sm)]
assert got == ["링크를", "저장을"], got                                                   # '제주' 는 OCR 화면 4장 중 3장에 나옴 → 흔한 단어라 버림
L2 = {"a.png": [("상품 링크 붙여넣기", 400, 300, 700, 340), ("후기 링크 보기", 400, 500, 700, 540)]}
two = [{"w": "후기", "s": 101.0}, {"w": "링크를", "s": 101.4}, {"w": "링크", "s": 109.0}]
got = z.match_words(two, [(100.0, "a.png")], L2, 100.0, 112.0, bl, sm)
assert [(m["said"], m["seen"]) for m in got] == [("후기", "후기 링크 보기"), ("링크를", "후기 링크 보기")], got   # 여러 줄이면 이어서 말한 단어가 든 줄, 혼자 말한 '링크' 는 버림

g4, r4 = z.plan([dict(t=110, x=900, y=170, w=300, h=760, conf=.9, why=["spotlight"])], 100, 130, [])
assert not g4 and "확대되지 않는다" in r4[0]["review"]                                      # 세로로 긴 칸은 16:9 로 키울 수 없다

# 커서: 크게 움직인 뒤 멈춘 자리
tr = [(i / 5, (100 + i * 30, 100)) for i in range(5)] + [(1 + i / 5, (250, 100)) for i in range(6)]
assert z.dwells(tr) == [(1.0, 250, 100)], z.dwells(tr)
full = np.full((300, 300), 240, np.uint8); t, m, *_ = z.ARROWS[3]
full[100:100 + t.shape[0], 150:150 + t.shape[1]] = t.astype(np.uint8)
cx, cy, cs = z.cursor(full, [(160, 110)])
assert cs > .9 and abs(cx - 151.5) <= 1 and abs(cy - 101.5) <= 1, (cx, cy, cs)
assert z.core("감귤을") == "감귤" and z.core("검색수랑") == "검색수" and z.core("제주") == "제주"
print("test_zone_find OK")
