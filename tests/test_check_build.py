"""check_video --build 검사: 급시작 구분(T0054), 효과 시각·잘라 쓰기(T0071). 실행: python tests/test_check_build.py"""
import json, sys, tempfile
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "scripts")]
from check_video import late_effects, load_build, rephrased, split_starts

# 1) T0048 실측 시각: B2 5건은 클립 경계에서 멀고(q05 끝 136.415, q07 끝 204.095), A 1:36.83 은 서론 클립 시작 96.833 위
sec = lambda edges: [{"t0": 0.0, "dur": 235.2, "props": {}, "audio": {"clips": [{"start": a, "dur": b - a} for a, b in edges]}}]
st = lambda *ts: [{"t": t, "type": "abrupt_start"} for t in ts]
bad, info = split_starts(st(79.71, 134.6, 136.25, 136.32, 203.0), sec([(92.073, 132.0), (132.663, 136.415), (200.615, 204.095)]))
assert not bad and len(info) == 5, (bad, info)
end = {"t": 50.0, "type": "abrupt_end"}
bad, info = split_starts(st(96.83) + [end], sec([(96.833, 130.0)]))
assert [i["type"] for i in bad] == ["edit_start", "abrupt_end"] and not info, (bad, info)

# 2) 구간 2개: 두 번째 구간의 시각은 앞 구간 길이(2초)만큼 밀린다
d = Path(tempfile.mkdtemp())
step = lambda *it: {"type": "stepbar", "t0": 0.0, "t1": 7.0, "steps": [{"text": x, "t": t} for x, t in it]}
for n, dur, subs, ev in (("a", 2, "안녕하세요", []),
                         ("b", 8, "링크 클릭하시고 신청하시고 3년을 했습니다 월 천만원 벌어요",
                          [step(("링크 클릭", 1.0), ("신청", 3.0)), {"type": "aside", "t0": 5.0, "t1": 6.0, "text": "3년 차"},
                           {"type": "bigtype", "t0": 6.0, "t1": 7.0, "text": "월 1,000만 원"}])):
    (d / n).mkdir()
    (d / n / "props.json").write_text(json.dumps({"fps": 30, "durationInFrames": dur * 30, "subs": [{"t0": 0, "t1": dur, "text": subs}], "events": ev}), encoding="utf-8")
    (d / n / "audio.json").write_text(json.dumps({"clips": []}), encoding="utf-8")
b = load_build([d / "a", d / "b"])
assert [s["t0"] for s in b] == [0.0, 2.0]
assert rephrased(b) == [(7.0, "3년 차")], rephrased(b)

# 3) '신청' 은 인식 시작 5.0 이지만 앞 0.5초가 무음 → 실제 5.5, 효과(5.0)가 0.5초 먼저. '링크' 는 맞음, '월' 은 말에서 못 찾음
sr = 16000
t = np.arange(10 * sr) / sr
x = np.sin(2 * np.pi * 200 * t) * 0.3 * (((t >= 3.0) & (t < 4.8)) | ((t >= 5.5) & (t < 6.2)))
ws = [{"w": "링크", "t0": 3.0, "t1": 3.5}, {"w": "신청하시고", "t0": 5.0, "t1": 6.2}]
off, unsure, n, total = late_effects(b, ws, x.astype(np.float32), sr)
assert (n, total) == (2, 3) and [(o[1], round(o[2], 2)) for o in off] == [("신청", -0.5)] and not unsure, (off, unsure, n, total)
# 앞말 꼬리(5.0~5.1)가 붙으면 확정 못 하니 들어 볼 곳으로, 단어를 말하고 쉰 것(5.0~5.5, 쉼, 5.9~)이면 조용히 넘긴다
tone = lambda *on: (np.sin(2 * np.pi * 200 * t) * 0.3 * sum((t >= a) & (t < c) for a, c in on)).astype(np.float32)
off, unsure, *_ = late_effects(b, ws, tone((3.0, 4.8), (5.0, 5.1), (5.5, 6.2)), sr)
assert not off and [o[1] for o in unsure] == ["신청"], (off, unsure)
assert late_effects(b, ws, tone((3.0, 4.8), (5.0, 5.5), (5.9, 6.2)), sr)[:2] == ([], [])
print("check build ok")
