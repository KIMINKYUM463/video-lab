from PIL import Image, ImageDraw
import json
from pathlib import Path
O = Path(r"C:/Users/김인겸/Desktop/shorts-templates/lab-work/t21g")
rows = json.load(open(O / "stills.json", encoding="utf-8"))
W, H = 320, 180
for g in range(2):
    rs = rows[g * 12:(g + 1) * 12]
    im = Image.new("RGB", (W * 3 + 150, H * len(rs)), "white"); d = ImageDraw.Draw(im)
    for i, r in enumerate(rs):
        d.text((4, i * H + 70), f"{r['tag']}\n{r['at']} {r['dur']}s", fill="black")
        for j, k in enumerate("amz"):
            f = Image.open(O / f"{r['tag']}_{k}.jpg"); f = f.resize((W, int(f.height * W / f.width)))
            im.paste(f, (150 + j * W, i * H))
    im.save(O / f"grid{g}.jpg", quality=80)
