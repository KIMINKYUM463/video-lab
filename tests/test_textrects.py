# python tests/test_textrects.py — 글자 줄은 잡고 카드 테두리는 안 잡는지 (합성 화면)
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'analyze'))
import numpy as np, cv2, add_textrects as T
im = np.full((1080, 1920, 3), 236, np.uint8)
cv2.rectangle(im, (90, 160), (710, 520), (150, 160, 190), 3)             # 속 빈 카드 테두리
cv2.rectangle(im, (95, 165), (705, 515), (255, 255, 255), -1)
cv2.putText(im, 'Setting one item', (120, 270), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (40, 40, 60), 2)
cv2.rectangle(im, (0, 0), (1920, 70), (30, 30, 40), -1)
cv2.putText(im, 'Title', (860, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)  # 어두운 띠 위 밝은 글자
r = T.rects(im)
assert len(r) == 2, r
inside = lambda b, x, y: b[0] <= x <= b[0] + b[2] and b[1] <= y <= b[1] + b[3]
assert any(inside(b, 200, 260) for b in r) and any(inside(b, 900, 40) for b in r), r
assert not any(b[2] > 500 for b in r), r                                    # 테두리(620px)는 없음
print('ok')
