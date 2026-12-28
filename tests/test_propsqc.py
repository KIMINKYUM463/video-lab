"""propsqc.py 정답 검증 (합성 props + 합성 원본 프레임). 실행: python tests/test_propsqc.py

1) 창 식(win_at): crops 가 없으면 창 그대로, full=1 확대면 화면 전체에 원본 일부.
2) 로고: 로고 자리(logoY=944)에서 긴 cine 카드 글자가 로고 밑으로 → logo, 짧은 글자 → 없음.
3) 글줄 넘침: 편집기 em 추정보다 실제 글꼴이 넓은 글줄('2~3시간 → 5분', 116px) → overflow, 짧은 글줄 → 없음.
4) 카드-장표: 원본 장표 아래쪽 글줄 위에 paper 카드 → card_text, 같은 글줄을 위쪽에 두면 → 없음, 카메라(잡음) 원본 → 없음.
   작은 단계 설명 글(글줄 높이 10~15) 위 카드 → card_small(card_text 아님), 장표 맨 아래 긴 출처 한 줄만 덮음 → 없음.
5) 확대 잘림: 원본 제목이 확대 창 양옆에서 잘림 → crop_clip, 창 안에 다 들어감 → 없음,
   창 가장자리 바로 밖에 패널 테두리(시연 창) → crop_panel(의도한 크롭).
6) 명조 글줄(key·cine = Batang 700): 실제 렌더 프레임 실측(2026-12-29)과 같은 글자 구성으로 폭 ±6px, 숫자 섞인 긴 줄 → overflow.
   글꼴에 없는 글자 → 대체 글꼴, 이모지 → Segoe UI Emoji 1.37em, 12-25 판 테마(k7~k11) 자막 모양. 넘친 글줄은 줄마다 따로 묶음.
글꼴이 없으면(PROPSQC_FONTS) 건너뛰지 않고 실패한다 — 글자 폭 측정이 이 검사의 핵심이라서.
"""
import os, sys, tempfile
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "analyze"))
os.environ.setdefault("PROPSQC_WORK", str(Path(tempfile.mkdtemp()) / "work"))
import propsqc as q  # noqa: E402

WIN = {"x": 480, "y": 58, "w": 1400, "bg": "#000"}


def props(**k):
    p = {"dur": 10, "theme": "k3", "style": "body", "win": WIN, "crops": [], "events": [], "subs": [], "clips": [], "logoY": 944}
    p.update(k)
    return p


def slide(lines, noise=False):
    """원본 장표 960x540 (BGR). lines = [(y, 글, 크기)]"""
    im = Image.new("RGB", (960, 540), (245, 245, 245))
    d = ImageDraw.Draw(im)
    for y, s, size in lines:
        f = q.font("P900", size)
        d.text((480 - f.getlength(s) / 2, y), s, font=f, fill=(20, 20, 20))
    a = np.array(im)[:, :, ::-1].copy()
    if noise:
        a = np.clip(a.astype(int) + np.random.default_rng(0).integers(-25, 25, a.shape), 0, 255).astype(np.uint8)
    return a


def test_win():
    scr, src, k = q.win_at(props(), 1.0)
    assert [round(v) for v in scr] == [480, 58, 1400, 788] and src[2] == 1920 and abs(k - 1400 / 1920) < 1e-9, (scr, src, k)
    p = props(crops=[{"t": 0, "x": 400, "y": 200, "w": 960, "d": 0, "full": 1}])
    scr, src, k = q.win_at(p, 1.0)
    assert [round(v) for v in scr] == [0, 0, 1920, 1080] and [round(v) for v in src] == [400, 200, 960, 540] and k == 2, (scr, src, k)
    # 창 테두리(frame=window 16px, content-box)만큼 영상이 밀린다. 확대(full=1)면 테두리 0 (2026-12-29 12-25-19 프레임 실측 16px)
    scr, _, _ = q.win_at(props(win=dict(WIN, frame="window")), 1.0)
    assert [round(v) for v in scr[:2]] == [496, 74], scr
    scr, _, _ = q.win_at(props(win=dict(WIN, frame="window"), crops=[{"t": 0, "x": 0, "y": 0, "w": 1920, "d": 0, "full": 1}]), 1.0)
    assert [round(v) for v in scr[:2]] == [0, 0], scr
    print("win ok")


def test_logo():
    long = {"type": "shout", "t0": 0, "t1": 5, "k": "cine", "text": "품질도, 가격도, 배송도 공급처에서 정해져요"}
    short = dict(long, text="짧은 말")
    L = q.poly_mask(q.logo_box(props()))
    a = int((q.poly_mask(q.shout_box(long)[1]) & L).sum())
    b = int((q.poly_mask(q.shout_box(short)[1]) & L).sum())
    assert a >= q.LOGO_PX > b, (a, b)
    hits = q.check_part(None, "body", props(events=[long]), src_frames=False)
    assert [h[2] for h in hits] == ["logo"], hits
    # 자막이 로고에 겹쳐도 외침이 뜬 동안은 자막이 꺼져 있으니 안 셈. _keep_subs(외침 중 자막 유지 수정안)면 셈
    sub = {"t0": 0, "t1": 5, "text": "품질도, 가격도, 배송도 공급처에서 정해져요 정말로 그렇습니다"}
    sh = dict(short, t1=5)
    n0 = [h for h in q.check_part(None, "body", props(events=[sh], subs=[sub]), src_frames=False) if h[3]["what"] == "sub"]
    n1 = [h for h in q.check_part(None, "body", props(events=[sh], subs=[sub], _keep_subs=1), src_frames=False) if h[3]["what"] == "sub"]
    n2 = [h for h in q.check_part(None, "body", props(subs=[sub]), src_frames=False) if h[3]["what"] == "sub"]
    assert not n0 and n1 and n2, (n0, n1, n2)
    print("logo ok", a, b)


def test_overflow():
    e = {"type": "lines", "t0": 0, "t1": 5, "k": "night", "items": [
        {"text": "영상은 AI로 무료", "t": 0.5, "icon": "🎞️"}, {"text": "캡컷 대신 윙스팜 AI", "t": 1, "icon": "✂️"},
        {"text": "2~3시간 → 5분", "t": 2, "hot": 1, "icon": "⏱️"}]}
    rows = q.lines_rows(e, 4.9)
    bad = [m["text"] for m, fs, need, w in rows if need > w]
    assert bad == ["2~3시간 → 5분"], [(m["text"], fs, round(need), w) for m, fs, need, w in rows]
    hits = q.check_part(None, "intro", props(style="intro", events=[e], logoY=0), src_frames=False)
    assert [h[2] for h in hits] == ["overflow"], hits
    print("overflow ok")


def test_card_text():
    shout = {"type": "shout", "t0": 0, "t1": 5, "k": "paper", "text": "설 전에 도착해야 선물이에요", "icon": "🎁"}
    full = [{"t": 0, "x": 0, "y": 0, "w": 1920, "d": 0, "full": 1}]
    p = props(events=[shout], crops=full)
    low = slide([(120, "1월에 올리면?", 40), (440, "택배 마감이 먼저 와요", 44)])
    high = slide([(60, "1월에 올리면?", 40), (140, "택배 마감이 먼저 와요", 44)])
    cam = slide([(440, "택배 마감이 먼저 와요", 44)], noise=True)
    kinds = lambda img: [h[2] for h in q.frame_hits(p, 2.0, img)]
    assert "card_text" in kinds(low), kinds(low)
    assert "card_text" not in kinds(high), kinds(high)
    assert "card_text" not in kinds(cam), kinds(cam)
    print("card_text ok")


def test_card_small():
    """2026-12-28-19 2:23.5 실측 재현: 카드가 단계 아래 작은 설명 글(1080 기준 20~28px)을 덮는데 글줄 높이 16 미만이라 card_text 를 못 냄.
    이전 코드는 card_small 이 없어 실패한다. 긴 출처 한 줄(폭/높이 > 20)은 작은 글이어도 결함 아님(여행 4편 6곳 모두 각주)."""
    shout = {"type": "shout", "t0": 0, "t1": 5, "k": "paper", "text": "설 전에 도착해야 선물이에요", "icon": "🎁"}
    p = props(events=[shout], crops=[{"t": 0, "x": 0, "y": 0, "w": 1920, "d": 0, "full": 1}])
    im = Image.new("RGB", (960, 540), (245, 245, 245))
    d = ImageDraw.Draw(im)
    f = q.font("P700", 13)
    for x in (260, 420, 580):                       # 단계 설명: 짧은 글 두 줄씩
        d.text((x, 440), "숙소를 소개", font=f, fill=(40, 40, 40)); d.text((x, 458), "나만의 링크", font=f, fill=(40, 40, 40))
    small = np.array(im)[:, :, ::-1].copy()
    im2 = Image.new("RGB", (960, 540), (245, 245, 245))
    ImageDraw.Draw(im2).text((250, 470), "출처: 국민여행조사 2025년 6월 발표 자료 · 문화체육관광부 · 한국문화관광연구원", font=q.font("P700", 12), fill=(40, 40, 40))
    foot = np.array(im2)[:, :, ::-1].copy()
    ks = lambda img: [h[2] for h in q.frame_hits(p, 2.0, img)]
    assert "card_small" in ks(small) and "card_text" not in ks(small), ks(small)
    assert not {"card_small", "card_text"} & set(ks(foot)), ks(foot)
    print("card_small ok")


def test_pin_gap():
    """k9 pin 외침은 inline-flex(gap 26) 안에 강조 조각이 각각 flex 항목이라 조각 사이마다 26px 이 생기고 조각 끝 공백은 없어진다.
    정답 = 12-27-19 10:23.8 완성본 카드 오른끝 1582(y=975 밝은 구간 끝 1546 + 둥근 끝 안쪽 36). 이전 식은 1559(−23)."""
    e = {"type": "shout", "t0": 0, "t1": 5, "k": "pin", "text": "\u201c언제 가세요?\u201d 물어보기", "hi": ["언제 가세요?"], "icon": "\U0001F4AC"}
    assert [x for x, _ in q.cut(e["text"], e["hi"])] == ["\u201c", "언제 가세요?", "\u201d 물어보기"]
    right = q.shout_box(e)[0][:, 0].max()
    assert abs(right - 1582) <= 8, right
    print("pin_gap ok", round(right))


def test_myth():
    """오해 카드(myth, 12-25 판 Myth.tsx)도 장표 글자를 덮는지 본다. 12-26-19 4:30 '월 수익이 무조건 20배' 칩이 '한 건 6,000원'을 덮은 것(사람 검수 medium)을
    이전 코드는 shout 만 봐서 놓쳤다. 칩 자리: 오른쪽 80·위 170, 완성본 프레임과 2px 안(props3/fr/myth_sbs_2619.png)."""
    e = {"type": "myth", "t0": 0, "t1": 8, "items": [{"text": "월 수익이 무조건 20배", "t": 0.5}], "tx": 3, "answer": {"text": "한 건의 무게가 다르다", "t": 5}}
    r = q.myth_rects(e, 2.0)
    assert len(r) == 2 and r[1][:, 0].max() == 1840 and abs(r[1][:, 0].min() - 1266) <= 6 and abs(r[1][:, 1].min() - 243) <= 4, r
    assert len(q.myth_rects(e, 5.5)) == 1 and abs(q.myth_rects(e, 5.5)[0][:, 0].min() - 1123) <= 6
    p = props(events=[e], crops=[{"t": 0, "x": 0, "y": 0, "w": 1920, "d": 0, "full": 1}])
    im = Image.new("RGB", (960, 540), (245, 245, 245))
    ImageDraw.Draw(im).text((700, 135), "한 건 6,000원", font=q.font("P900", 40), fill=(20, 20, 20))
    img = np.array(im)[:, :, ::-1].copy()
    ks = [h[2] for h in q.frame_hits(p, 2.0, img)]
    assert "card_text" in ks, ks
    print("myth ok")


def test_crop_clip():
    img = slide([(240, "윙스팜 AI 라이트로 직접 해 보기", 56)])
    zoom = props(crops=[{"t": 0, "x": 300, "y": 170, "w": 1260, "d": 0, "full": 1}])
    wide = props(crops=[{"t": 0, "x": 0, "y": 0, "w": 1920, "d": 0, "full": 1}])
    z = [h for h in q.frame_hits(zoom, 1.0, img) if h[2] == "crop_clip"]
    assert {h[3]["side"] for h in z} == {"left", "right"}, z
    assert not [h for h in q.frame_hits(wide, 1.0, img) if h[2] == "crop_clip"]
    assert all(not h[3]["panel"] for h in z), z
    # 시연 창(테두리 있는 패널) 바로 안쪽으로 일부러 자른 확대 → crop_panel (의도한 크롭), crop_clip 아님
    pan = slide([(240, "윙스팜 AI 라이트로 직접 해 보기", 58)])
    cv2.rectangle(pan, (100, 60), (860, 480), (60, 60, 60), 2)  # 테두리-글자 틈 16px 이상(실제 녹화 패널과 같음)
    zoom2 = props(crops=[{"t": 0, "x": 280, "y": 170, "w": 1360, "d": 0, "full": 1}])
    zp = q.frame_hits(zoom2, 1.0, pan)
    assert {h[2] for h in zp if h[2].startswith("crop")} == {"crop_panel"}, [(h[2], h[3]) for h in zp]
    print("crop_clip ok")


def test_lines_serif():
    """key(호텔 키카드)·cine 글줄 = Batang 700(가짜 굵게) + Segoe UI Emoji. 2026-12-29 렌더 프레임 실측으로 맞춘 값.
    정답(같은 글자 구성의 실제 렌더 잉크 끝): 이모지+한글 6자 3어절 92px = 775px(줄 폭 780 안), 숫자 섞인 줄은 잘림.
    이전 코드(BH 로 재고 이모지 1.2em)는 653px·737px 로 재서 잘림을 놓쳤다."""
    e = {"type": "lines", "t0": 0, "t1": 9, "k": "key", "w": 780, "size": 92, "items": [
        {"text": "오늘 바로 시작", "t": 0, "icon": "\U0001F511"}, {"text": "쿠폰+이벤트 함께 받기", "t": 1, "icon": "\U0001F381"}]}
    e2 = {"type": "lines", "t0": 0, "t1": 9, "k": "key", "w": 780, "size": 90, "items": [
        {"text": "2층 30~40만 원", "t": 0, "icon": "\U0001F3E8"}, {"text": "7~8배 상승", "t": 1, "icon": "\U0001F4C8"},
        {"text": "카드 30,000~5,000원", "t": 2, "icon": "\u2708\ufe0f"}]}
    rows = q.lines_rows(e, 8) + q.lines_rows(e2, 8)
    need = {m["text"]: n for m, fs, n, w in rows}
    assert abs(need["오늘 바로 시작"] - 775) <= 6, need          # 실측 775(같은 구성), 이전 코드 653
    assert abs(need["7~8배 상승"] - 621) <= 15, need            # 실측 621~633(같은 구성 2줄)
    bad = [m["text"] for m, fs, n, w in rows if n > w]
    assert bad == ["쿠폰+이벤트 함께 받기", "2층 30~40만 원", "카드 30,000~5,000원"], [(m["text"], fs, round(n)) for m, fs, n, w in rows]
    # 글꼴에 없는 글자: BH 에 '·' 없음 → 대체 글꼴, 이모지는 Segoe UI Emoji 1.37em, FE0F 는 폭 없음
    assert [f for _, f in q.runs("\u2708\ufe0f a·", "BH")] == ["EMOJI", "BH", "BH", "FB"], q.runs("\u2708\ufe0f a·", "BH")
    assert abs(q.text_w("\U0001F511", "SERIF", 100) - 137.3) < 0.5
    assert q.THEME_SUB["k11"] == "key" and q.SUB_LOOK["key"][0] == "P700"   # 12-25 판 테마 k7~k11 자막
    # key 외침 상자 높이: Batang 100px + 이모지 줄 = 실측 185(줄 높이 131 = Segoe UI Emoji 1.33em + 여백·테두리 54), 아래 끝 = 1080-90
    box = q.shout_box({"type": "shout", "t0": 0, "t1": 5, "k": "key", "text": "오늘 확인 → 바로 시작", "icon": "\U0001F4E7"})[0]
    assert abs((box[:, 1].max() - box[:, 1].min()) - 185) <= 6 and box[:, 1].max() == 990, box
    print("lines_serif ok", {k: round(v) for k, v in need.items()})


def test_group():
    g = q.group([(1, 2, "logo", {}), (2.5, 3.5, "logo", {}), (9, 10, "logo", {}), (1, 2, "badge", {})])
    assert [(c["type"], c["t0"], c["t1"], c["n"]) for c in g] == [("badge", 1, 2, 1), ("logo", 1, 3.5, 2), ("logo", 9, 10, 1)], g
    ov = q.group([(1, 5, "overflow", {"text": "가"}), (2, 5, "overflow", {"text": "나"})])  # 넘친 글줄은 줄마다 따로
    assert [c["detail"]["text"] for c in ov] == ["가", "나"], ov
    print("group ok")


if __name__ == "__main__":
    test_win()
    test_logo()
    test_overflow()
    test_lines_serif()
    test_card_text()
    test_card_small()
    test_pin_gap()
    test_myth()
    test_crop_clip()
    test_group()
    print("ALL OK")
