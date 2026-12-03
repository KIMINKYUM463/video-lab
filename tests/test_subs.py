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
segs = r["segments"]
assert len(segs) == 1, [(s["t0"], s["t1"]) for s in segs]
s = segs[0]
assert abs(s["t0"] - 1.0) <= 0.11 and abs(s["t1"] - 3.0) <= 0.11, (s["t0"], s["t1"])
assert abs(s["y1"] - ys.max()) <= 3 and abs(s["y0"] - ys.min()) <= 3, (s["y0"], s["y1"], ys.min(), ys.max())
assert abs((s["x0"] + s["x1"]) / 2 - W / 2) <= 4, (s["x0"], s["x1"])
assert s["lines"] == 1 and s["rgb"][0] >= 238
print("subs ok:", round(s["t0"], 2), round(s["t1"], 2), (s["x0"], s["y0"], s["x1"], s["y1"]), "정답 y", ys.min(), ys.max())
