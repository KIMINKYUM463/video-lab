"""check_flash 계단 검사: 흐림+어둡게가 한 프레임에 켜지고 꺼지면 잡고, 고른 페이드·평범한 컷·punch 끝 암전(63%)은 넘기는지 확인.
실행: python tests/test_flash_step.py
합성 260프레임(정답 [60, 90]): 30~38 고른 페이드(흐림+어둡게) · 60 한 프레임에 꺼짐 · 90 한 프레임에 켜짐 · 120 다른 장면 컷 ·
150 더 밝은 장면 컷 · 180 검은 화면 컷 · 200 검은 화면에서 컷 · 220~222 punch 꼴 끝(한 프레임 63%).
실제 자료(선택): 환경 변수 FLASH_EVIDENCE = night1229 작업 폴더. qflash/out 의 질문 카드 렌더(74개판 = 19·93 계단, 고친 판 = 없음),
blurfix/out/after_punch.mp4(없음), fxreg8/qkeep/A·B 정지 화면 37~40(B 만 39). 없으면 건너뛴다."""
import os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from check_flash import flashes

H, W, rng = 216, 384, np.random.default_rng(2)
img = lambda lo=0: np.kron(rng.integers(lo, 256, (27, 48)), np.ones((8, 8)))
A, C, D = img(), img(), img(110)
BLUR = sum(np.roll(np.roll(A, y, 0), x, 1) for y in range(-6, 7, 3) for x in range(-6, 7, 3)) / 25
mix = lambda k: A * (1 - k) + BLUR * 0.6 * k            # k=1: 흐림 + 어둡게 다 켜짐
FADE = (1 - np.cos(np.linspace(0, np.pi, 11)[1:-1])) / 2  # easeIO 9프레임


def frame(i):
    if i < 30: return A
    if i < 39: return mix(FADE[i - 30])
    if i < 60: return mix(1)
    if i < 90: return A
    if i < 120: return mix(1)
    if i < 150: return C
    if i < 180: return D
    if i < 200: return np.zeros_like(A)
    if i < 220: return mix(1)
    return mix([0.37, 0.07][i - 220] if i < 222 else 0)   # punch 끝: 첫 프레임에 63%


def video(frames, name):
    v = Path(tempfile.mkdtemp()) / name
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "ffv1", str(v)],
                   input=b"".join(np.clip(f, 0, 255).astype(np.uint8).tobytes() for f in frames), check=True)
    return v


got = flashes(video((frame(i) for i in range(260)), "step.mkv"))
assert got == [60, 90], got
print("step synthetic ok", got)

ev = os.environ.get("FLASH_EVIDENCE")
if ev:
    ev = Path(ev)
    for rel, want in [("qflash/out/qplain_ed74.mp4", [19, 93]), ("qflash/out/qplain_edfix.mp4", []),
                      ("qflash/out/qplain_edfix2.mp4", []), ("blurfix/out/after_punch.mp4", [])]:
        assert (r := flashes(ev / rel)) == want, (rel, r)
        print("step real ok", rel, r)
    from PIL import Image
    for k, want in [("A", []), ("B", [2])]:  # 정지 화면 37·38·39·40 → 39 가 2번
        fs = [np.asarray(Image.open(p).convert("L").resize((W, H)), np.float32) for p in sorted((ev / "fxreg8/qkeep" / k).glob("qplain_*.png"))]
        assert len(fs) == 4 and (r := flashes(video(fs, f"q{k}.mkv"))) == want, (k, len(fs), r)
        print("step stills ok", k, r)
else:
    print("FLASH_EVIDENCE 없음: 실제 자료 검사 건너뜀")
