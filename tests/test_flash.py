"""check_flash 가 빠른 확대는 넘기고 진짜 1프레임 튐은 잡는지 확인 (T0065). 실행: python tests/test_flash.py
합성 140프레임: 10~19 빠른 확대(튐 아님) · 40 한 장만 다른 그림 · 70 컷보다 1프레임 먼저 바뀜 · 100 평범한 컷 · 120~130 검은 화면을 거치는 페이드(튐 아님)."""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from check_flash import flashes

H, W, rng = 216, 384, np.random.default_rng(1)
big = lambda: np.kron(rng.integers(0, 256, (27, 48)), np.ones((8, 8))).astype(np.uint8)
A, B, C, D = big(), big(), big(), big()


def zoom(img, s):
    y, x = ((np.arange(n) - n / 2) / s + n / 2 for n in (H, W))
    return img[y.astype(int)][:, x.astype(int)]


def frame(i):
    if i < 40:
        return zoom(A, 1 + 0.025 * np.clip(i - 9, 0, 10))
    if i == 40:
        return B
    if i < 70:
        return zoom(A, 1.25)
    if i == 70:
        return D
    return B if i < 100 else (C * min(1, abs(i - 125) / 5)).astype(np.uint8)


v = Path(tempfile.mkdtemp()) / "flash.mkv"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "ffv1", str(v)],
               input=b"".join(frame(i).tobytes() for i in range(140)), check=True)
got = flashes(v)
assert got == [40, 70], got
assert flashes(v, 60, 30) == [70]  # 시작프레임·길이 사용법
print("flash ok", got)
