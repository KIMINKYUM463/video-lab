"""눈으로 흰 아이콘 슬라이드라 확인한 정지 run 9개가 속한 흰 구간(luma>215) 시작/끝 프레임을 뽑아 같은 슬라이드인지 본다."""
import json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
WORK = Path(r"C:/Users/김인겸/Desktop/shorts-templates/lab-work"); O = WORK / "t21g"
SRC = Path.home() / "Downloads/AI윙스랩_새소재편집"
ws = json.loads((O / "white_slides.json").read_text(encoding="utf-8"))
# 흰 아이콘 슬라이드로 눈 확인한 정지 run (v, t0)
seen = [("P3", 655.8), ("P4", 300.6), ("P5", 222.1), ("P6", 617.1), ("P8", 87.2), ("P9", 86.7), ("P10", 365.4), ("P12", 108.8), ("P12", 117.8)]
import numpy as np
res, tiles = [], []
for v, ts in seen:
    c = np.loadtxt(WORK / f"인터뷰짬뽕_{v}/frame_diff.csv", delimiter=",", skiprows=1)
    t, luma = c[:, 1], c[:, 4]
    i = np.searchsorted(t, ts + 1)
    a = i
    while a > 0 and luma[a - 1] > 215: a -= 1
    b = i
    while b < len(t) - 1 and luma[b + 1] > 215: b += 1
    r = dict(v=v, still_t0=ts, white_t0=round(float(t[a]), 1), white_t1=round(float(t[b]), 1), white_dur=round(float(t[b] - t[a]), 1))
    res.append(r); print(r)
    for k, tt in (("s", t[a] + 0.3), ("e", t[b] - 0.3)):
        p = O / f"w_{v}_{int(ts)}_{k}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.2f}", "-i", str(SRC / v / f"인터뷰짬뽕_{v}.mp4"),
                        "-frames:v", "1", "-vf", "scale=320:-2", str(p)], check=True)
    tiles.append((f"{v} {r['white_t0']}-{r['white_t1']}", O / f"w_{v}_{int(ts)}_s.jpg", O / f"w_{v}_{int(ts)}_e.jpg"))
im = Image.new("RGB", (790, 180 * len(tiles)), "white"); d = ImageDraw.Draw(im)
for i, (lab, s, e) in enumerate(tiles):
    d.text((4, i * 180 + 80), lab, fill="black")
    im.paste(Image.open(s), (150, i * 180)); im.paste(Image.open(e), (470, i * 180))
im.save(O / "white_grid.jpg", quality=80)
(O / "white_icon_slides.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
