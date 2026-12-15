"""쉼 줄이기(engine/pause_trim.py) 합성 테스트: 말끝·말시작을 아는 소리로 확인.
실행: python tests/test_pause_trim.py"""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import pause_trim as p

SR = 48000
rng = np.random.default_rng(0)


def talk(spans, total, bed_db=-70, amp=0.2):
    """spans 안에만 220Hz 소리. 끝 100ms 는 어미처럼 서서히 줄어든다."""
    t = np.arange(int(total * SR)) / SR
    x = rng.normal(0, 10 ** (bed_db / 20), len(t))
    for a, b in spans:
        x += amp * np.sin(2 * np.pi * 220 * t) * ((t >= a) & (t < b)) * np.clip((b - t) / 0.1, 0, 1)
    return x.astype(np.float32)


spans = [(0.5, 2.0), (3.0, 4.5), (4.8, 6.0)]  # 쉼 1.0초(줄임), 0.3초(그대로)
x = talk(spans, 6.5)
edl = p.trim(x, SR, 0.5, 6.0)
assert len(edl) == 2 and edl[0][0] == 0.5 and edl[1][1] == 6.0, edl
(_, cut_out), (cut_in, _) = edl
assert 2.0 + 0.03 <= cut_out <= 2.3 and 2.7 <= cut_in <= 3.0 - 0.03, edl   # 말끝 뒤·말시작 앞 여유
y = p.render(x, SR, edl)
assert len(y) == sum(round(b * SR) - round(a * SR) for a, b in edl)           # 화면과 길이 일치
gap = [b - a for a, b in p.quiet_runs(y, SR, 0.15)]
assert all(abs(g - 0.3) <= 0.03 for g in gap) and len(gap) == 2, gap

# 이어지는 조각(화면만 바꾼 컷)은 소리가 원본 그대로여야 한다
assert np.array_equal(p.render(x, SR, [(0.5, 1.0), (1.0, 1.9)]), x[int(0.5 * SR):int(1.9 * SR)])
# 스테레오도 같은 길이
assert p.render(np.stack([x, x], 1), SR, edl).shape == (len(y), 2)

runs = p.quiet_runs(x, SR)
# STT 시각 보정: 0.2초 이른 시작, 0.1초 이른 끝. 말 한가운데는 None
assert abs(p.snap(runs, 2.8, "start") - 3.0) <= 0.02
assert abs(p.snap(runs, 1.9, "end") - 2.0) <= 0.02
assert p.snap(runs, 3.9, "start") is None

# 크기가 18dB 작은 두 번째 화자도 말로 본다
q = talk([(0.5, 8.0)], 16) + talk([(8.6, 12.0), (12.2, 15.5)], 16, amp=0.2 * 10 ** (-18 / 20))
assert len(p.trim(q, SR)) == 2, p.trim(q, SR)

# 실내 잡음이 있는 긴 쉼(8초)도 끝까지 찾는다 (본편 녹화 s2 에서 2~5초 쉼이 잘게 끊겨 남던 문제)
z = p.trim(talk([(0.5, 4.0), (12.0, 15.0)], 16, bed_db=-55), SR)
assert len(z) == 2 and abs((z[0][1] - 4.0) + (12.0 - z[1][0]) - 0.3) <= 0.05, z

# 배경음이 크면 자르지 않는다
assert len(p.trim(talk(spans, 6.5, bed_db=-35), SR)) == 1
# 소리가 없거나 아주 짧아도 죽지 않는다
assert p.trim(np.zeros(100, np.float32), SR) == [(0.0, 0.002)]
try:
    p.trim(x, SR, keep=0.05)
    raise SystemExit("keep 하한 검사가 없다")
except ValueError:
    pass
print("pause_trim ok")
