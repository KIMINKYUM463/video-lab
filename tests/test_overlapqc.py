"""overlapqc.py 정답 검증. 실행: python tests/test_overlapqc.py

1) 합성 프레임(정답을 만들어 넣음):
   - overlap: 본문 글줄 위에 카드가 올라옴 → covered, 카드가 걷힘 → revealed, 카드 밑에서 글줄이 나타남 → revealed,
              빈 바탕 위 카드 등장 / 빈 바탕 자막 교체 / 위쪽 형광펜 → 후보 아님
   - badge:   채운 원+숫자 바로 옆(0px)에 제목 → bad, 12px 띄움 → 정상, 속 빈 원('ㅇ' 모양) → 배지 아님
   - clip:    큰 제목이 화면 오른쪽 끝 밖으로 나감 → 후보, 가운데 제목·잡음 → 없음,
              안 보이는 패널 끝 잘림(가로선 2개가 같은 열에서 끝남) → 후보, 가로선 없음 → 없음,
              보이는 패널 양쪽 테두리에서 같은 제목 잘림 → border 후보, 한쪽만·안 잘림 → 없음
   - logo:    로고 밑으로 들어간 자막 첫 글자 → 접촉값 >0, 떨어진 글자 → 0
   - group:   3초 안 후보 묶기, 1샘플 badge 버리기, 배지 짝·자막 띠 규칙, 탭 줄(같은 크기 원 4r 간격) 배지 제외, 카메라 장면 clip 제외
   - camera:  잡음 바탕+살색 덩어리 → 카메라, 장표·살색 없음·빨간 사과 → 아님
   - ticker:  하단 흐르는 글 띠가 화면 양끝에서 잘려도 clip 아님
   - window:  (2차) 녹화 창 안 스크롤 → win≥0.8 이라 overlap 아님, 창 아래 테두리를 넘는 배너 → 후보 유지
2) OVERLAPQC_SRC(완성본 폴더, <날짜>/<날짜>_최종.mp4) 가 있으면 12-23~26 검수 high 13건을 ±6초 잘라 돌려
   종류가 맞는 후보가 나오는지 assert. 틀림으로 판정된 실제 후보 11곳(REAL_NEG: 배너 페이드·책장·탭·녹화 창 안 변화)은 다시 안 나오는지,
   면책 문구 가림 3곳(REAL_KEEP)은 계속 나오는지 assert.
   없으면 건너뜀. 끄기: OVERLAPQC_REAL=0
"""
import os, sys, tempfile
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "analyze"))
os.environ.setdefault("OVERLAPQC_WORK", str(Path(tempfile.mkdtemp()) / "work"))
import overlapqc as oq  # noqa: E402

W, H = oq.W, oq.H
FONT = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "malgunbd.ttf"


def font(size):
    try:
        return ImageFont.truetype(str(FONT), size)
    except OSError:
        return ImageFont.load_default()


def canvas(bg=(235, 238, 240)):
    return Image.new("RGB", (W, H), bg)


def text(im, xy, s, size=30, fill=(40, 40, 40)):
    ImageDraw.Draw(im).text(xy, s, font=font(size), fill=fill)
    return im


def bgr(im):
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def card(im, box=(150, 395, 810, 470), fill=(250, 240, 200), word="설 전에 도착해야 선물이에요"):
    d = ImageDraw.Draw(im)
    d.rectangle(box, fill=fill, outline=(200, 60, 40), width=3)
    d.text((box[0] + 40, box[1] + 18), word, font=font(30), fill=(30, 30, 30))
    return im


def slide():
    im = canvas()
    text(im, (200, 60), "신선식품은 더 일찍 마감", 56)
    text(im, (90, 380), "예전엔 연휴 시작 3~4일 전에 발송 마감을 했어요.", 34)
    text(im, (90, 440), "하루만 늦어도 선물이 아니라 과일 한 상자예요.", 34)
    return im


def test_overlap():
    base = slide()
    covered = card(slide())
    e = oq.overlap_event(bgr(base), bgr(covered))
    assert e and e["score"] >= 3, e
    e = oq.overlap_event(bgr(covered), bgr(base))
    assert e and e["score"] >= 3, e
    # 카드 밑에서 글줄이 나타남 (덮개가 먼저 있고 장표가 나중에 깔림)
    only_card = card(text(canvas(), (200, 60), "신선식품은 더 일찍 마감", 56))
    e = oq.overlap_event(bgr(only_card), bgr(covered))
    assert e and e["score"] >= 3, e
    # 음성: 빈 바탕 위 카드 등장
    empty = text(canvas(), (200, 60), "신선식품은 더 일찍 마감", 56)
    e = oq.overlap_event(bgr(empty), bgr(card(text(canvas(), (200, 60), "신선식품은 더 일찍 마감", 56))))
    assert e is None or e["score"] < 3, e
    # 음성: 빈 바탕 자막 교체
    s1 = text(text(canvas(), (200, 60), "제목", 56), (260, 470), "첫 번째 자막 문장이에요", 32, (20, 20, 20))
    s2 = text(text(canvas(), (200, 60), "제목", 56), (230, 470), "두 번째로 바뀐 자막이에요", 32, (20, 20, 20))
    e = oq.overlap_event(bgr(s1), bgr(s2))
    assert e is None or e["score"] < 3, e
    # 음성: 위쪽 제목 형광펜 등장 (글자 위가 아니라 뒤에 깔림)
    t1 = text(canvas(), (200, 60), "신선식품은 더 일찍 마감", 56)
    t2 = canvas()
    ImageDraw.Draw(t2).rectangle((420, 95, 700, 125), fill=(255, 225, 90))
    text(t2, (200, 60), "신선식품은 더 일찍 마감", 56)
    e = oq.overlap_event(bgr(t1), bgr(t2))
    assert e is None or e["score"] < 3, e
    print("overlap ok")


def badge_card(gap, hollow=False):
    im = Image.new("RGB", (W, H), (30, 32, 36))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 100, 420, 400), 16, fill=(45, 48, 52))
    cx, cy, r = 90, 160, 18
    if hollow:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(240, 120, 40), width=5)
    else:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(240, 120, 40))
        d.text((cx - 6, cy - 13), "1", font=font(22), fill=(255, 255, 255))
    d.text((cx + r + gap, cy - 18), "시크릿 모드 검색", font=font(30), fill=(250, 220, 90))
    return bgr(im)


def test_badge():
    b = [x for x in oq.badges(badge_card(0)) if abs(x["c"][0] - 90) < 6]
    assert b and b[0]["bad"], b
    b = [x for x in oq.badges(badge_card(12)) if abs(x["c"][0] - 90) < 6]
    assert b and not b[0]["bad"], b
    b = [x for x in oq.badges(badge_card(0, hollow=True)) if abs(x["c"][0] - 90) < 6]
    assert not b, b
    print("badge ok")


def test_clip():
    im = Image.new("RGB", (W, H), (225, 110, 30))
    text(im, (300, 220), "윙스팜 AI 라이트로 직접 해 보기", 90, (255, 255, 255))
    assert oq.edge_clip(bgr(im)), "오른쪽 잘림을 못 잡음"
    im = Image.new("RGB", (W, H), (225, 110, 30))
    text(im, (250, 220), "시연 제목", 90, (255, 255, 255))
    assert not oq.edge_clip(bgr(im))
    rng = np.random.default_rng(0)
    noise = np.clip(rng.normal(120, 18, (H, W, 3)), 0, 255).astype(np.uint8)
    assert not oq.edge_clip(bgr(Image.fromarray(noise))), "글자 없는 잡음(카메라 바탕)"
    # 보이지 않는 패널 경계에서 잘린 글자: 오른쪽 절반을 바탕색으로 덮어 '분' 을 반쯤 자름 (12-26 1:57)
    im = Image.new("RGB", (W, H), (20, 25, 70))
    text(im, (120, 250), "2~3시간 → 5분", 60, (110, 220, 250))
    x0, _, x1, _ = ImageDraw.Draw(im).textbbox((120, 250), "2~3시간 → 5분", font=font(60))
    xc = x1 - 25  # "분" 의 ㅂ 오른쪽 세로획을 잘라 가로획 4개가 같은 열에서 끝나게 (실제 12-26 117초와 같은 모양)
    for yl in (200, 360):  # 패널 구분선(12-26 처럼 잘린 열에서 같이 끝남)
        ImageDraw.Draw(im).line((80, yl, 700, yl), fill=(70, 90, 220), width=2)
    a = np.array(im)
    a[:, xc:] = (20, 25, 70)
    cuts = [c for c in oq.edge_clip(bgr(Image.fromarray(a))) if c["where"] == "panel"]
    assert cuts and abs(cuts[0]["x"] - (xc - 1)) <= 2, (xc, cuts)
    assert not [c for c in oq.edge_clip(bgr(im)) if c["where"] == "panel"], "안 잘린 글줄은 후보 아님"
    im2 = Image.new("RGB", (W, H), (20, 25, 70))
    text(im2, (120, 250), "2~3시간 → 5분", 60, (110, 220, 250))
    b = np.array(im2)
    b[:, xc:] = (20, 25, 70)
    assert not [c for c in oq.edge_clip(bgr(Image.fromarray(b))) if c["where"] == "panel"], "패널 경계 증거(같은 열에서 끝나는 선) 없으면 후보 아님"
    # 보이는 패널(파란 상자) 안 제목이 양쪽 테두리에서 잘림 (12-24 13:43) → border, 한쪽만 닿으면 후보 아님
    def panel(title_x, size):
        im = Image.new("RGB", (W, H), (0, 0, 0))
        pan = Image.new("RGB", (700, 395), (40, 100, 220))
        text(pan, (title_x, 170), "윙스팜 AI 라이트로 직접 해 보기", size, (255, 255, 255))
        im.paste(pan, (130, 20))
        ImageDraw.Draw(im).rectangle((130, 20, 829, 414), outline=(90, 140, 240), width=1)
        return bgr(im)
    both = [c for c in oq.edge_clip(panel(-60, 80)) if c["where"] == "border"]
    assert {c["side"] for c in both} == {"left", "right"}, both
    assert not [c for c in oq.edge_clip(panel(-60, 40)) if c["where"] == "border"], "왼쪽만 잘림"
    assert not [c for c in oq.edge_clip(panel(40, 40)) if c["where"] == "border"], "안 잘림"
    print("clip ok")


def test_logo():
    """고정 로고(30샘플 내내 같은 자리) 옆에 자막 글자가 닿으면 접촉 비율이 커지고, 떨어져 있으면 작다."""
    def crop(touch, k):
        im = Image.new("RGB", (240, 97), (240, 240, 240))
        d = ImageDraw.Draw(im)
        d.text((100 if touch else 175, 22), "얼마에"[k % 3], font=font(60), fill=(20, 20, 20))  # 12-24 처럼 첫 글자가 로고 밑으로 들어감(로고가 위에 그려짐)
        d.rounded_rectangle((15, 40, 125, 80), 18, fill=(60, 65, 80))
        d.text((35, 48), "AI랩", font=font(22), fill=(255, 255, 255))
        return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2GRAY)
    near = oq.logo_contact([crop(True, k) for k in range(30)])
    far = oq.logo_contact([crop(False, k) for k in range(30)])
    # 합성은 접촉 길이가 짧아 값이 작다(0.017). 실제 12-24 3:40·4:06 로고-자막 접촉은 0.08~0.14, 12-23 은 0~0.02 → 문턱 0.06 은 실측으로 정함
    assert np.median(near) > 0.01 and np.median(far) == 0, (np.median(near), np.median(far))
    print("logo ok")


def test_group():
    hits = [(10.0, "badge", {}), (10.5, "badge", {}), (12.0, "badge", {}), (30.0, "badge", {}),
            (50.0, "overlap", {"score": 4, "bbox": [0, 0, 1, 1], "kind": "covered"})]
    g = oq.group(hits, fps=2.0)
    assert [(s["type"], s["t0"], s["t1"]) for s in g] == [("badge", 10.0, 12.5), ("overlap", 50.0, 50.5)], g
    # 배지: 짝(같은 크기, 같은 줄/열) 있는 원만, 아래 자막 띠 원은 버림
    raw = [{"t": 1.0, "ov": None, "cl": [], "bd": [{"c": [60, 134, 17], "gap": 0}, {"c": [290, 134, 17], "gap": 9}]},
           {"t": 2.0, "ov": None, "cl": [], "bd": [{"c": [60, 134, 17], "gap": 0}]},
           {"t": 3.0, "ov": None, "cl": [], "bd": [{"c": [60, 470, 17], "gap": 0}, {"c": [300, 470, 17], "gap": 0}]}]
    assert [t for t, k, _ in oq.hits_of(raw)] == [1.0], oq.hits_of(raw)
    # (3차) 같은 크기 원이 4r 간격으로 나란한 탭 줄(12-21-19 '1숙소 2사진 3영상…' 칩)은 배지 아님.
    # 탭 줄이 한 샘플에서만 촘촘히 보이고 다음 샘플엔 띄엄띄엄 잡혀도 10초 안이면 뺀다. 카드마다 하나인 번호 배지(13r 간격)는 그대로
    tab = lambda t, xs: {"t": t, "ov": None, "cl": [], "bd": [{"c": [x, 122, 13], "gap": 0} for x in xs]}
    raw = [tab(1.0, [524, 582, 639, 697, 754]), tab(1.5, [524, 639, 754]), tab(30.0, [60, 290, 520])]
    assert [t for t, k, _ in oq.hits_of(raw) if k == "badge"] == [30.0] * 3, oq.hits_of(raw)
    # (3차) 바깥 획이 두 프레임 모두에 있는 퍼짐(spread2)이 5 미만이면 페이드 배너로 보고 버린다. spread2 없는 예전 raw 는 통과
    ev = lambda sp2: {"score": 12, "spread": 12, "spread2": sp2, "kind": "covered", "bbox": [0, 0, 1, 1]}
    raw = [{"t": 1.0, "ov": ev(0), "bd": [], "cl": []}, {"t": 2.0, "ov": ev(5), "bd": [], "cl": []},
           {"t": 3.0, "ov": {k: v for k, v in ev(0).items() if k != "spread2"}, "bd": [], "cl": []}]
    assert [t for t, k, _ in oq.hits_of(raw)] == [2.0, 3.0], oq.hits_of(raw)
    # (3차) 카메라 장면(cam) 샘플의 clip 은 버린다(책장 책등·판서 글씨). 그래픽 장면 clip 은 그대로
    cl = [{"where": "frame", "side": "right", "x": 959, "y0": 200, "y1": 260, "runs": 3}]
    raw = [{"t": 1.0, "ov": None, "bd": [], "cl": cl, "cam": True}, {"t": 2.0, "ov": None, "bd": [], "cl": cl, "cam": False},
           {"t": 3.0, "ov": None, "bd": [], "cl": cl}]  # cam 없는 예전 raw 는 그래픽으로 본다
    assert [t for t, k, _ in oq.hits_of(raw)] == [2.0, 3.0], oq.hits_of(raw)
    print("group ok")


def test_camera():
    """camera_scene: 잡음 바탕(카메라) + 살색 얼굴 덩어리 → True. 평평한 장표, 살색 없는 잡음, 채도 높은 빨강(사과 녹화) → False."""
    rng = np.random.default_rng(5)
    noise = np.clip(rng.normal(110, 14, (H, W, 3)), 0, 255).astype(np.uint8)
    face = noise.copy()
    cv2.ellipse(face, (480, 200), (70, 95), 0, 0, 360, (120, 150, 205), -1)  # BGR 살색
    face = np.clip(face.astype(np.int16) + rng.integers(-3, 4, face.shape), 0, 255).astype(np.uint8)
    assert oq.camera_scene(face), "카메라+얼굴"
    assert not oq.camera_scene(noise), "살색 없음"
    assert not oq.camera_scene(bgr(slide())), "장표"
    apple = noise.copy()
    cv2.ellipse(apple, (480, 200), (70, 95), 0, 0, 360, (40, 40, 210), -1)  # 채도 높은 빨강
    assert not oq.camera_scene(apple), "빨간 사과"
    print("camera ok")


def test_ticker():
    """하단 흐르는 글 띠(12-21-07 속보 띠, 0.955~0.985H)가 화면 양끝에서 잘려도 clip 후보가 아니다 (아래 8% 는 검사 안 함)."""
    im = Image.new("RGB", (W, H), (235, 238, 240))
    ImageDraw.Draw(im).rectangle((0, int(0.95 * H), W, H), fill=(220, 40, 40))
    text(im, (-30, int(0.952 * H)), "● AI 여행숏폼 프로그램 무료 공개  ● 숙소 링크 하나로 대본·목소리·자막까지  ● 여행 숏폼 계정 31곳 조사", 15, (255, 255, 255))
    assert not oq.edge_clip(bgr(im)), oq.edge_clip(bgr(im))
    print("ticker ok")


def window_frame(shift=0, card_box=None):
    """어두운 바탕 위 녹화 창(흰 사각형+테두리) 안에 표 글줄. shift 가 바뀌면 창 안 표의 막대 길이가 바뀐다. card_box 면 창 아래 테두리를 넘는 배너."""
    im = Image.new("RGB", (W, H), (20, 28, 60))
    d = ImageDraw.Draw(im)
    d.rectangle((100, 40, 860, 440), fill=(250, 250, 250), outline=(120, 200, 240), width=3)
    text(im, (130, 60), "상품 목록 화면", 30)
    for k in range(9):  # 왼쪽 이름 칸은 그대로, 오른쪽 막대 길이만 바뀜(12-26 10:35 녹화 속 기간 막대 표)
        text(im, (130, 258 + k * 16), f"{k + 1}월 제철", 12)
        d.rectangle((260, 262 + k * 16, 260 + (520 if shift == 0 else 200 + 20 * k), 270 + k * 16), fill=(60, 170, 120))
    if card_box:
        card(im, card_box)
    return bgr(im)


def test_window():
    """(2차) 녹화 창 안쪽 변화(스크롤)는 창 테두리가 세 변을 둘러싸 win ≥0.8 → overlap 후보에서 뺀다.
    창 아래 테두리를 넘어 걸친 배너(12-26 13:38 면책 가림 모양)는 win 이 작아 그대로 후보."""
    e = oq.overlap_event(window_frame(0), window_frame(1))
    assert e and e["score"] >= 3 and e["spread"] >= 8 and e["spread2"] >= 5 and e["win"] >= 0.8, e  # 이전 규칙은 모두 통과
    assert not oq.hits_of([{"t": 1.0, "ov": e, "bd": [], "cl": []}]), "녹화 창 안쪽 변화는 후보 아님"
    e = oq.overlap_event(window_frame(0), window_frame(0, card_box=(150, 395, 810, 470)))
    assert e and e["score"] >= 3 and e["win"] < 0.8, e
    ev = lambda win: {"score": 12, "spread": 12, "spread2": 9, "win": win, "kind": "covered", "bbox": [0, 0, 1, 1]}
    raw = [{"t": 1.0, "ov": ev(0.95), "bd": [], "cl": []}, {"t": 2.0, "ov": ev(0.59), "bd": [], "cl": []}]
    assert [t for t, k, _ in oq.hits_of(raw)] == [2.0], oq.hits_of(raw)
    print("window ok")


REAL = [("2026-12-23", 290.0, "a"), ("2026-12-23", 484.0, "a"), ("2026-12-23", 378.0, "c"), ("2026-12-23", 560.0, "c"),
        ("2026-12-23", 922.0, "b"), ("2026-12-25", 228.0, "a"), ("2026-12-25", 330.0, "c"), ("2026-12-25", 359.0, "a"),
        ("2026-12-24", 826.0, "b"), ("2026-12-26", 117.0, "b"), ("2026-12-26", 212.0, "a"), ("2026-12-26", 393.8, "a"), ("2026-12-26", 470.0, "a")]


# (3차) 틀림으로 판정된 실제 후보: 이 시각 ±0.5초에 해당 종류 후보가 다시 나오면 안 된다 (pub-1223 재검수·tune-1223 판정)
REAL_NEG = [("2026-12-22", 268.5, "a"), ("2026-12-22", 365.0, "a"), ("2026-12-22", 447.5, "a"),     # 빈 곳 위 배너 페이드
            ("2026-12-21-07", 40.0, "b"), ("2026-12-21-07", 395.0, "b"),                         # 카메라 장면 책장
            ("2026-12-21-19", 280.0, "c"), ("2026-12-21-19", 300.0, "c"),                        # 단계 탭 줄
            ("2026-12-22", 857.5, "a"), ("2026-12-24", 898.5, "a"),                              # (2차) 녹화 창 안 스크롤·페이지 전환
            ("2026-12-26", 652.0, "a"), ("2026-12-26", 678.0, "a")]
# (2차) 녹화 창 규칙이 지우면 안 되는 진짜 가림: 실제 매출 패널 아래 면책 문구를 배너·자막이 가림(win 0~0.59)
REAL_KEEP = [("2026-12-26", 818.0), ("2026-12-26", 831.0), ("2026-12-21-21", 1105.5)]


def test_real():
    src = Path(os.environ.get("OVERLAPQC_SRC", "__none__"))
    if os.environ.get("OVERLAPQC_REAL", "1") == "0" or not src.exists():
        print("real: 건너뜀 (영상 없음)")
        return
    hit = 0
    for day, t, typ in REAL:
        v = src / day / f"{day}_최종.mp4"
        if not v.exists():
            continue
        raw = oq.scan(v, 2.0, max(0.0, t - 6), t + 6)
        segs = oq.group(oq.hits_of(raw), 2.0)
        fam = {"a": {"overlap"}, "b": {"clip"}, "c": {"badge"}}[typ]
        got = [(s["type"], s["t0"], s["t1"]) for s in segs if s["type"] in fam]
        print(f"real {day} {t:7.1f} 정답 {typ} → {got or '없음'}")
        hit += bool(got)
    print(f"real 재현 {hit}/{len(REAL)}")
    assert hit >= 0.8 * len(REAL), hit
    for day, t, typ in REAL_NEG:
        v = src / day / f"{day}_최종.mp4"
        if not v.exists():
            continue
        segs = oq.group(oq.hits_of(oq.scan(v, 2.0, max(0.0, t - 6), t + 6)), 2.0)
        fam = {"a": {"overlap"}, "b": {"clip"}, "c": {"badge"}}[typ]
        bad = [(s["type"], s["t0"], s["t1"]) for s in segs if s["type"] in fam and s["t0"] - 0.5 <= t <= s["t1"] + 0.5]
        print(f"real-neg {day} {t:7.1f} {typ} → {bad or '없음'}")
        assert not bad, (day, t, bad)
    for day, t in REAL_KEEP:
        v = src / day / f"{day}_최종.mp4"
        if not v.exists():
            continue
        segs = oq.group(oq.hits_of(oq.scan(v, 2.0, max(0.0, t - 6), t + 6)), 2.0)
        got = [(s["type"], s["t0"], s["t1"]) for s in segs if s["type"] == "overlap" and s["t0"] - 0.5 <= t <= s["t1"] + 0.5]
        print(f"real-keep {day} {t:7.1f} → {got or '없음'}")
        assert got, (day, t)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test_overlap()
    test_badge()
    test_clip()
    test_logo()
    test_group()
    test_camera()
    test_ticker()
    test_window()
    test_real()
    print("ALL OK")
