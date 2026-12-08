"""너무 짧은 샷 검사(check_video.short_shots)가 합성 영상의 4프레임 샷만 잡는지 확인. 실행: python tests/test_short_shot.py"""
import os, subprocess, sys, tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
tmp = Path(tempfile.mkdtemp())
os.environ["VLAB_WORK"] = str(tmp / "work")
sys.path[:0] = [str(LAB / "scripts")]
import check_video
from check_video import vlab

# 30fps: 빨강 30 · 파랑 4(튐) · 초록 30 · 노랑 15(기준 12 이상이라 정상) · 흰색 30 프레임
segs = [("red", 30), ("blue", 4), ("green", 30), ("yellow", 15), ("white", 30)]
args = []
for c, n in segs:
    args += ["-f", "lavfi", "-i", f"color={c}:s=320x180:r=30:d={n / 30:.4f}"]
v = tmp / "segs.mkv"
subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", "".join(f"[{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1[v]",
                "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(v)], check=True)

ev = vlab.frames(v, sheets=0)
assert [c["frame"] for c in ev["cuts"]] == [30, 34, 64, 79], ev["cuts"]
got = check_video.short_shots(ev["cuts"], 30)
assert got == [(1.0, 4)], got
print("short shot ok", got)
