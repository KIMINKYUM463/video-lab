# T0051: Gemini 장면 요약 출력 + 그 시각 프레임 추출 → 영상별 그리드(눈 확인용)
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
W = Path(__file__).resolve().parents[2].parent / "lab-work"
IDS = ["dmBfiGigRfY", "hAemnPctML4", "HcmWo88rwPQ", "l5tZ9mT0SV0", "8qv3rGJazRw"]
for vid in IDS:
    sc = json.load(open(W / vid / "gemini_0.0-120.0.json", encoding="utf-8"))["result"]["scenes"]
    out = W / "T0051" / vid; out.mkdir(exist_ok=True)
    tiles = []
    for s in sc:
        t = float(s["t"])
        print(vid, t, "|", s["technique"], "|", s["what_on_screen"][:70], "|", s["design"][:70])
        if t >= 120: continue
        f = out / f"{t:06.1f}.jpg"
        if not f.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(W / "T0051" / f"{vid}.mp4"),
                            "-frames:v", "1", "-q:v", "3", str(f)], check=True)
        tiles.append((t, f))
    tw, th = 427, 240
    g = Image.new("RGB", (tw * 4, th * ((len(tiles) + 3) // 4)), "white"); d = ImageDraw.Draw(g)
    for i, (t, f) in enumerate(tiles):
        x, y = tw * (i % 4), th * (i // 4)
        g.paste(Image.open(f).resize((tw, th)), (x, y)); d.rectangle([x, y, x + 60, y + 18], fill="black"); d.text((x + 3, y + 3), f"{t:.0f}s", fill="yellow")
    g.save(W / "T0051" / f"grid_{vid}.jpg", quality=80)
