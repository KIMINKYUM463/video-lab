"""레퍼런스 자막 crop 과 후보 폰트 렌더의 글자 모양 겹침(IoU)으로 폰트 후보 순위를 낸다.
python experiments/typography/font_match.py <frame.png> "<자막 문장>" x0 y0 x1 y1 <out.png>
같은 문장을 각 폰트로 그리고, 글자 영역 bbox 를 레퍼런스 bbox 크기에 맞춰 늘린 뒤 이진 마스크 IoU 를 잰다.
IoU 는 '모양 유사도' 지표일 뿐 폰트 확정 근거가 아니다 → 결정적 글자 비교 이미지를 함께 본다."""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

F = "C:/Windows/Fonts/"
LF = str(Path.home() / "AppData/Local/Microsoft/Windows/Fonts") + "/"
CANDS = {"Pretendard Regular": LF + "Pretendard-Regular.otf", "Pretendard Medium": LF + "Pretendard-Medium.otf",
         "Pretendard SemiBold": LF + "Pretendard-SemiBold.otf", "Pretendard Bold": LF + "Pretendard-Bold.otf",
         "Noto Sans KR (VF 기본)": F + "NotoSansKR-VF.ttf", "Malgun Gothic": F + "malgun.ttf", "Malgun Gothic Bold": F + "malgunbd.ttf"}


def mask_of(gray, thr=200):
    m = gray >= thr
    ys, xs = np.where(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def render(path, text, size=200, variation=None):
    if not Path(path).exists():
        alt = Path(F) / Path(path).name
        path = str(alt)
    f = ImageFont.truetype(path, size)
    if variation:
        try: f.set_variation_by_axes(variation)
        except Exception: pass
    im = Image.new("L", (size * len(text), size * 2), 0)
    ImageDraw.Draw(im).text((20, 20), text, font=f, fill=255)
    return mask_of(np.array(im), 128)


def main():
    frame, text, x0, y0, x1, y1, out = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]), sys.argv[7]
    g = cv2.cvtColor(cv2.imread(frame), cv2.COLOR_BGR2GRAY)[y0 - 4:y1 + 5, x0 - 4:x1 + 5]
    ref = mask_of(g)
    H, W = ref.shape
    rows = []
    tiles = [np.pad(ref.astype(np.uint8) * 255, 6)]
    for name, p in CANDS.items():
        try:
            m = render(p, text)
        except Exception as e:
            print(name, "실패", e); continue
        ratio = (m.shape[1] / m.shape[0]) / (W / H)  # 글자 폭/높이 비 차이 = 자간·글자폭 차이
        mm = cv2.resize(m.astype(np.uint8) * 255, (W, H), interpolation=cv2.INTER_AREA) >= 128
        iou = (mm & ref).sum() / (mm | ref).sum()
        ink = mm.mean() / ref.mean()  # 잉크 양 비 = 굵기 차이 (1보다 크면 후보가 더 굵음)
        rows.append((iou, name, round(ratio, 3), round(ink, 3)))
        tiles.append(np.pad(mm.astype(np.uint8) * 255, 6))
    for iou, name, ratio, ink in sorted(rows, reverse=True):
        print(f"{iou:.3f}  {name:24s} 폭/높이비 {ratio}  잉크비 {ink}")
    cv2.imwrite(out, np.vstack(tiles))


main()
