"""T0025 검증: subs.json 의 색별 구간에서 고르게 n개 골라 구간 중간 프레임 하단 띠를 한 장에 모은다 (눈 확인용).
python research/scripts/t25_color_sheet.py <영상> <color> [n=24] → ../lab-work/<이름>/sheets/t25_<color>.png
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "analyze"))
from vlab import out_dir

video, color = Path(sys.argv[1]), sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 24
d = out_dir(video)
segs = [s for s in json.loads((d / "subs.json").read_text(encoding="utf-8"))["segments"] if s["color"] == color]
pick = [segs[i] for i in np.linspace(0, len(segs) - 1, min(n, len(segs))).astype(int)] if segs else []
tiles = []
for s in pick:
    t = (s["t0"] + s["t1"]) / 2
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=640:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    im = im[int(im.shape[0] * 0.6):]
    cv2.putText(im, f"{t:.1f}s {s['rgb']}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    tiles.append(im)
    print(f"{s['t0']:.2f}-{s['t1']:.2f} rgb={s['rgb']} y={s['y0']}-{s['y1']} lines={s['lines']}")
if tiles:
    (d / "sheets").mkdir(exist_ok=True)
    if len(tiles) % 2:
        tiles.append(np.zeros_like(tiles[0]))
    grid = np.vstack([np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)])
    (d / "sheets" / f"t25_{color}.png").write_bytes(cv2.imencode(".png", grid)[1].tobytes())
