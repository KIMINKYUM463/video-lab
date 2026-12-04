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
# 정지한 노란 글씨는 픽셀로는 노란 자막과 구분 못 함(알려진 한계) → 흰 자막만 검사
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
