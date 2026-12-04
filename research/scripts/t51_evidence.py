# T0051: 새 기술 근거 프레임(영상ID, 초, 라벨)을 큰 그리드 한 장으로
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
W = Path(__file__).resolve().parents[2].parent / "lab-work" / "T0051"
EV = [("dmBfiGigRfY", 3.5, "VJ-15 money"), ("dmBfiGigRfY", 4.0, "VJ-14 X"), ("dmBfiGigRfY", 14.5, "VJ-16 docs"),
      ("dmBfiGigRfY", 21.0, "VJ-17 3split"), ("dmBfiGigRfY", 34.0, "VJ-18 sum"), ("dmBfiGigRfY", 50.5, "VJ-19 phone"),
      ("8qv3rGJazRw", 17.5, "VJ-19 paper"), ("8qv3rGJazRw", 57.5, "VJ-19 laptop"), ("l5tZ9mT0SV0", 48.0, "VJ-19 monitor"),
      ("8qv3rGJazRw", 83.0, "VJ-20 card"), ("HcmWo88rwPQ", 93.0, "VJ-21 steps"), ("l5tZ9mT0SV0", 72.0, "VJ-22 memo"),
      ("HcmWo88rwPQ", 25.0, "VJ-23 demo"), ("hAemnPctML4", 52.0, "VJ-24 arrive"), ("HcmWo88rwPQ", 105.5, "VJ-14 X2"),
      ("dmBfiGigRfY", 42.0, "VJ-25 vert")]
tw, th = 640, 360
g = Image.new("RGB", (tw * 4, th * 4), "white"); d = ImageDraw.Draw(g)
for i, (vid, t, lab) in enumerate(EV):
    f = W / "ev" / f"{vid}_{t}.jpg"; f.parent.mkdir(exist_ok=True)
    if not f.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(W / f"{vid}.mp4"), "-frames:v", "1", "-q:v", "2", str(f)], check=True)
    x, y = tw * (i % 4), th * (i // 4)
    g.paste(Image.open(f).resize((tw, th)), (x, y)); d.rectangle([x, y, x + 230, y + 16], fill="black")
    d.text((x + 3, y + 3), f"{lab} {vid[:4]} {t}s", fill="yellow")
g.save(W / "evidence.jpg", quality=85)
