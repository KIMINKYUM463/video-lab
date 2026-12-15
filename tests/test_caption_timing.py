"""대사 자막 시각 보정 검사 (2026-12-16): python tests/test_caption_timing.py"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from caption_timing import refine_subs, MIN_SHOW_S

SR = 16000
t = np.arange(SR * 12) / SR
on = np.ones(len(t), bool)
for a, b in ((2.2, 2.6), (5.2, 5.6), (8.2, 8.7)):  # 단어 시작 2.0·5.0·8.0 뒤 0.2초는 앞말 꼬리, 그다음 쉼
    on[(t >= a) & (t < b)] = False
audio = np.where(on, 0.3, 0.003) * np.sin(2 * np.pi * 220 * t)
W = lambda a, b: {"w": "x", "t0": a, "t1": b}
words = {"segments": [{"words": [W(0.5, 1.0), W(1.0, 2.0), W(2.0, 2.9), W(3.5, 4.2), W(5.0, 5.9), W(8.0, 9.0), W(10.0, 10.5)]}]}
S = lambda a, b, **k: {"t0": a, "t1": b, "text": "x", **k}
subs = [S(0.5, 2.0), S(2.0, 3.5, hi=["x"]), S(3.5, 4.4), S(5.0, 7.0), S(8.0, 9.1), S(10.0, 11.0)]
out = refine_subs(subs, words, audio, SR)
near = lambda a, b: abs(a - b) <= 0.02
assert near(out[1]["t0"], 2.5) and out[1]["hi"] == ["x"], "말 시작(2.6) 0.1초 전, 다른 키는 그대로"
assert out[0]["t1"] == out[1]["t0"], "붙어 있던 앞 줄은 새 줄이 뜰 때까지 남는다"
assert near(out[3]["t0"], 5.5) and out[2]["t1"] == 4.4, "원래 떨어져 있던 앞 줄의 끝은 그대로"
assert near(out[4]["t0"], 9.1 - MIN_SHOW_S), "짧은 줄은 최소 표시 시간을 지키는 데까지만 늦춘다"
assert out[2]["t0"] == 3.5 and out[5] == subs[5], "쉼이 없으면 그대로"
assert all(x["t1"] <= y["t0"] for x, y in zip(out, out[1:])), "겹침 없음"
assert subs[1]["t0"] == 2.0, "입력은 그대로"
assert refine_subs(out, words, audio, SR) == out, "두 번 돌려도 그대로"
assert refine_subs([S(2.3, 4.0)], words, audio, SR)[0]["t0"] == 2.3, "단어 시작이 아닌(손으로 맞춘) 시각은 그대로"
# 구간 시각과 소리·단어 시각이 다를 때: props 0초 = 소리 1초 = 단어 1초
assert near(refine_subs([S(1.0, 2.5)], words, audio, SR, 1.0, -1.0)[0]["t0"], 1.5), "offset"
print("caption_timing ok")
