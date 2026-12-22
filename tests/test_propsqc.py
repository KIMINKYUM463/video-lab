"""propsqc.py 정답 검증 (합성 props + 합성 원본 프레임). 실행: python tests/test_propsqc.py

1) 창 식(win_at): crops 가 없으면 창 그대로, full=1 확대면 화면 전체에 원본 일부.
2) 로고: 로고 자리(logoY=944)에서 긴 cine 카드 글자가 로고 밑으로 → logo, 짧은 글자 → 없음.
3) 글줄 넘침: 편집기 em 추정보다 실제 글꼴이 넓은 글줄('2~3시간 → 5분', 116px) → overflow, 짧은 글줄 → 없음.
4) 카드-장표: 원본 장표 아래쪽 글줄 위에 paper 카드 → card_text, 같은 글줄을 위쪽에 두면 → 없음, 카메라(잡음) 원본 → 없음.
5) 확대 잘림: 원본 제목이 확대 창 양옆에서 잘림 → crop_clip, 창 안에 다 들어감 → 없음,
   창 가장자리 바로 밖에 패널 테두리(시연 창) → crop_panel(의도한 크롭).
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


def test_group():
    g = q.group([(1, 2, "logo", {}), (2.5, 3.5, "logo", {}), (9, 10, "logo", {}), (1, 2, "badge", {})])
    assert [(c["type"], c["t0"], c["t1"], c["n"]) for c in g] == [("badge", 1, 2, 1), ("logo", 1, 3.5, 2), ("logo", 9, 10, 1)], g
    print("group ok")


if __name__ == "__main__":
    test_win()
    test_logo()
    test_overflow()
    test_card_text()
    test_crop_clip()
    test_group()
    print("ALL OK")
