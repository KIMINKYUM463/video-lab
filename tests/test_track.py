# python tests/test_track.py — 합성 스크롤: 버튼이 0.5초 멈췄다가 0.3초 동안 위로 125px, 그 뒤 화면 밖으로
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'analyze'))
import numpy as np, cv2, track_callouts as T
def frame(dy):
    g = np.full((1080, 1920), 240, np.uint8)
    for k in range(12):  # 배경 글자 줄(스크롤에 같이 움직임)
        cv2.putText(g, f'line {k} text here', (600, 80 + k * 90 + dy), cv2.FONT_HERSHEY_SIMPLEX, 1, 90, 2)
    cv2.rectangle(g, (605, 434 + dy), (995, 486 + dy), 20, -1)
    cv2.putText(g, 'AI script', (720, 470 + dy), cv2.FONT_HERSHEY_SIMPLEX, 1, 255, 2)
    return g
fps = 15
dys = [0] * 8 + [-25, -60, -100, -125] + [-125] * 6
tr, lost, low = T.track([frame(d) for d in dys], [605, 434, 390, 52], fps, 10.0, 0.6)
assert lost is None and low > 0.9, (lost, low)
assert tr[-1]["dy"] == -125 and all(p["dx"] == 0 for p in tr), tr
assert any(p["dy"] == 0 and p["t"] > 10.4 for p in tr), tr  # 멈춘 마지막 표본이 들어 있어야 미리 안 움직인다
# 화면 밖으로 나가면 놓친 것으로 끝냄
tr, lost, low = T.track([frame(d) for d in [0, 0, 200, 450, 700]], [605, 434, 390, 52], fps, 0.0, 0.6)
assert lost is not None and lost <= 4 / fps + 1e-6, (lost, tr)
# 다른 화면으로 바뀌면(일치도 낮음) 끝냄
blank = np.full((1080, 1920), 240, np.uint8)
tr, lost, low = T.track([frame(0), frame(0), blank], [605, 434, 390, 52], fps, 0.0, 0.6)
assert lost is not None and abs(lost - 2 / fps) < 1e-6, (lost, low)
print('ok')
