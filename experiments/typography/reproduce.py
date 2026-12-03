"""자막 프리셋으로 레퍼런스 프레임 위에 같은 문장을 다시 그려 원본과 나란히 비교한다.
python experiments/typography/reproduce.py <preset.json> <원본프레임.png> <자막없는배경프레임.png> "<문장>" <out.png>
배경 프레임 = 같은 샷에서 자막이 없는 프레임 (없으면 원본을 그대로 쓰고 위에 덮어 그린다)."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

LF = Path.home() / "AppData/Local/Microsoft/Windows/Fonts"


def draw(bg, text, p):
    W, H = bg.size
    f = ImageFont.truetype(str(LF / p["font_file"]) if (LF / p["font_file"]).exists() else p["font_file"], p["font_px"])
    tr = p["tracking_em"] * p["font_px"]
    widths = [f.getlength(c) for c in text]
    tw = sum(widths) + tr * (len(text) - 1)
    x = W * p["center_x_ratio"] - tw / 2
    y = H * p["baseline_y_ratio"]
    layer = Image.new("L", bg.size, 0)
    d = ImageDraw.Draw(layer)
    xx = x
    for c, w in zip(text, widths):
        d.text((xx, y), c, font=f, fill=255, anchor="ls")
        xx += w + tr
    out = bg.convert("RGB")
    sh = p.get("shadow")
    if sh:
        s = layer.filter(ImageFilter.GaussianBlur(sh["blur_px"])).point(lambda v: int(v * sh["opacity"]))
        out.paste(Image.new("RGB", bg.size, (0, 0, 0)), (sh["dx"], sh["dy"]), s)
    out.paste(Image.new("RGB", bg.size, tuple(p["color_rgb"])), (0, 0), layer)
    return out


if __name__ == "__main__":
    p = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    ref = Image.open(sys.argv[2]).convert("RGB")
    bg = Image.open(sys.argv[3]).convert("RGB")
    rep = draw(bg, sys.argv[4], p)
    W, H = ref.size
    box = (0, int(H * 0.82), W, H)
    a, b = ref.crop(box), rep.crop(box)
    comb = Image.new("RGB", (W, (box[3] - box[1]) * 2 + 6), (255, 0, 0))
    comb.paste(a, (0, 0)); comb.paste(b, (0, box[3] - box[1] + 6))
    comb.save(sys.argv[5])
    ga = np.asarray(a.convert("L"), float); gb = np.asarray(b.convert("L"), float)
    ma, mb = ga >= 200, gb >= 200
    print("글자 마스크 IoU", round((ma & mb).sum() / max(1, (ma | mb).sum()), 3), "| 평균 밝기차", round(abs(ga - gb).mean(), 2))
