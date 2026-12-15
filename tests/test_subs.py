"""자막 측정 정답 테스트: 위치·크기·등장/퇴장을 아는 자막을 그린 영상으로 subs.py 를 검증. 실행: python tests/test_subs.py"""
import os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analyze"))
tmp = Path(tempfile.mkdtemp())
os.environ["VLAB_WORK"] = str(tmp / "work")
import importlib, vlab, subs
importlib.reload(vlab); importlib.reload(subs)

W, H, FPS = 1280, 720, 30
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 40)
frames = tmp / "f"
frames.mkdir()
# 1~3초: 하단 중앙 흰 글자+검은 테두리 자막. 회색 배경(맨투맨 같은 밝은 회색 덩어리 포함)은 자막으로 잡히면 안 됨
for i in range(4 * FPS):
    im = Image.new("RGB", (W, H), (120, 110, 100))
    d = ImageDraw.Draw(im)
    d.rectangle([100, 450, 500, 700], fill=(224, 222, 225))  # 오검출 함정
    # 노란 포장지 글씨 함정(T0025 oqn 166~169s): 흰 자막 줄 묶음에 붙으면 y0 가 위로 늘어난다
    d.text((W // 2, 570), "SALE 50%", font=font, fill=(240, 200, 20), anchor="ms", stroke_width=2, stroke_fill=(20, 20, 20))
    if FPS <= i < 3 * FPS:
        d.text((W // 2, 640), "자막 측정 테스트입니다", font=font, fill=(255, 255, 255), anchor="ms",
               stroke_width=3, stroke_fill=(20, 20, 20))
    im.save(frames / f"{i:04d}.png")
v = tmp / "subs.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(frames / "%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(v)], check=True)

# 정답 bbox (그린 자막의 흰 채움)
ref = Image.new("L", (W, H), 0)
ImageDraw.Draw(ref).text((W // 2, 640), "자막 측정 테스트입니다", font=font, fill=255, anchor="ms")
ys, xs = np.where(np.array(ref) >= 128)

r = subs.run(v, fps=10)
# 4초짜리 영상이라 노란 글씨가 고정 글씨 문턱(9초)에 못 미친다 → 흰 자막만 검사. 고정 글씨는 아래 T0053 에서 본다
segs = [s for s in r["segments"] if s["color"] == "white"]
assert len(segs) == 1, [(s["t0"], s["t1"]) for s in segs]
s = segs[0]
assert abs(s["t0"] - 1.0) <= 0.11 and abs(s["t1"] - 3.0) <= 0.11, (s["t0"], s["t1"])
assert abs(s["y1"] - ys.max()) <= 3 and abs(s["y0"] - ys.min()) <= 3, (s["y0"], s["y1"], ys.min(), ys.max())
assert abs((s["x0"] + s["x1"]) / 2 - W / 2) <= 4, (s["x0"], s["x1"])
assert s["lines"] == 1 and s["rgb"][0] >= 238
assert s["color"] == "white"
print("subs ok:", round(s["t0"], 2), round(s["t1"], 2), (s["x0"], s["y0"], s["x1"], s["y1"]), "정답 y", ys.min(), ys.max())

# T0025 색 자막 정답: 흰(출연자) / 노랑(진행자) 교대. 같은 문구·같은 자리에서 색만 바뀌어도 구간을 나눠야 한다.
# 노란 간판(큰 덩어리)·노란 옷 같은 함정은 자막으로 잡히면 안 됨
YEL = (255, 221, 0)
truth = [(1.0, 3.0, "white", "출연자 대답 자막입니다"), (3.5, 5.5, "yellow", "진행자 질문 자막이에요?"),
         (6.0, 8.0, "yellow", "같은 문구 색만 바뀜"), (8.0, 10.0, "white", "같은 문구 색만 바뀜")]
frames2 = tmp / "f2"
frames2.mkdir()
for i in range(11 * FPS):
    im = Image.new("RGB", (W, H), (120, 110, 100))
    d = ImageDraw.Draw(im)
    d.rectangle([900, 440, 1200, 640], fill=(240, 200, 30), outline=(30, 30, 30), width=4)  # 노란 간판 함정
    d.rectangle([100, 450, 500, 700], fill=(224, 222, 225))
    t = i / FPS
    for a, b, c, txt in truth:
        if a <= t < b:
            d.text((W // 2, 640), txt, font=font, fill=YEL if c == "yellow" else (255, 255, 255), anchor="ms",
                   stroke_width=3, stroke_fill=(20, 20, 20))
    im.save(frames2 / f"{i:04d}.png")
v2 = tmp / "subs_color.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(frames2 / "%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(v2)], check=True)
r2 = subs.run(v2, fps=6)  # 실제 측정 기본 fps 로: 완료 조건 ±0.2s
got = [(round(s["t0"], 2), round(s["t1"], 2), s["color"]) for s in r2["segments"]]
assert len(got) == len(truth), got
for (a, b, c, _), (g0, g1, gc) in zip(truth, got):
    assert gc == c and abs(g0 - a) <= 0.2 and abs(g1 - b) <= 0.2, (truth, got)
assert r2["summary"]["by_color"]["yellow"]["segments"] == 2 and r2["summary"]["by_color"]["white"]["segments"] == 2
print("color subs ok:", got)

# T0053: 14초 내내 멈춰 있는 노란 이름표는 자막이 아니고, 그 옆 흰 자막을 가려서도 안 된다(WH5eIp60MLw 실측 사례).
# 빨강(흰 테두리)·하늘(검은 테두리) 자막은 잡고, 빨간·하늘 물건과 흰 자막 속 빨간 강조 단어는 따로 잡지 않는다.
RED, SKY = (235, 30, 30), (60, 200, 255)
truth3 = [(1.0, 3.0, "white", "이름표 옆 흰 자막입니다"), (3.5, 5.5, "yellow", "진행자 질문 자막이에요?"),
          (6.0, 8.0, "red", "절대 하지 마세요"), (8.5, 10.5, "sky", "두 눈과 손가락"), (11.0, 13.0, "white", "한 달에 얼마 벌어요")]
frames3 = tmp / "f3"
frames3.mkdir()
for i in range(14 * FPS):
    im = Image.new("RGB", (W, H), (120, 110, 100))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1000, 470, 1120, 550], 20, fill=RED, outline=(20, 20, 20), width=4)  # 빨간 로고 함정
    d.ellipse([60, 470, 160, 570], fill=SKY, outline=(255, 255, 255), width=4)
    d.text((140, 645), "릴리", font=font, fill=(240, 200, 20), anchor="ms", stroke_width=3, stroke_fill=(20, 20, 20))  # 흰 자막보다 5px 아래
    for a, b, c, txt in truth3:
        if a <= i / FPS < b:
            if c == "red":
                d.text((W // 2, 640), txt, font=font, fill=RED, anchor="ms", stroke_width=4, stroke_fill=(255, 255, 255))
            else:
                d.text((W // 2, 640), txt, font=font, fill={"white": (255, 255, 255), "yellow": YEL, "sky": SKY}[c], anchor="ms",
                       stroke_width=3, stroke_fill=(20, 20, 20))
            if a == 11.0:
                d.text((W // 2 + 260, 642), "천만 원", font=font, fill=RED, anchor="ms", stroke_width=3, stroke_fill=(20, 20, 20))
    im.save(frames3 / f"{i:04d}.png")
v3 = tmp / "subs_static.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(frames3 / "%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(v3)], check=True)
r3 = subs.run(v3, fps=6)
got = [(round(s["t0"], 2), round(s["t1"], 2), s["color"]) for s in r3["segments"]]
# 노란 자막이 노란 이름표와 같은 줄이면 그동안만 모양이 달라져 남는다 → 노란 구간은 자막 시간과 같아야 한다
assert len(got) == len(truth3), got
for (a, b, c, _), (g0, g1, gc) in zip(truth3, got):
    assert gc == c and abs(g0 - a) <= 0.2 and abs(g1 - b) <= 0.2, (truth3, got)
assert not {"sig", "px"} & set(r3["segments"][0]) and (tmp / "work/subs_static/subs_crops").glob("*.png")
print("static/red/sky ok:", got)


def cand(on):
    sig = np.zeros((16, 256), bool)
    sig[4:12, 120:136] = True
    return [{"color": "yellow", "x0": 600, "x1": 680, "y0": 600, "y1": 640, "sig": sig, "px": 500}] if on else []


short = [cand(i % 12 < 4) for i in range(6 * 60)]  # '네' 0.7초씩 되풀이 20초: 자막으로 남긴다
subs.drop_static(short, 6)
assert sum(map(len, short)) == 120
plate = [cand(i % 36 < 24) for i in range(6 * 60)]  # 앵글이 바뀔 때마다 4초씩 나오는 이름표: 버린다
subs.drop_static(plate, 6)
assert sum(map(len, plate)) == 0
print("static rule ok")
