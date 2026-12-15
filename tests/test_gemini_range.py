"""gemini_video.out_of_range: 요청 구간 밖 시각 검출 (T0036). 합성 JSON + 실제 4차 응답 형태."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analyze"))
from gemini_video import out_of_range

r = {"hook_ends_t": 11, "silences_felt": [{"t": 26, "len_guess_s": 1.2}],
     "screen_recordings": [{"t0": 0, "t1": 7}, {"t0": 144, "t1": 199}]}
bad = out_of_range(r, 0, 120)
assert bad == [(".screen_recordings[1].t0", 144), (".screen_recordings[1].t1", 199)], bad
assert out_of_range(r, None, None) == []           # 전체 영상 분석은 검사 안 함
assert out_of_range({"t": 120.8}, 0, 120) == []     # 1s 허용
assert out_of_range({"t": 5}, 60, 120) == [(".t", 5)]  # 구간 상대 시각으로 답한 경우도 표시
assert out_of_range(None, 0, 120) == []             # 파싱 실패
print("test_gemini_range OK")

from gemini_video import fix_mss
a = {"scenes": [{"t": 5}, {"t": 59}, {"t": 100}, {"t": 157}, {"t": 200}]}
assert fix_mss(a, 0.0, 120.0) == 3 and [s["t"] for s in a["scenes"]] == [5, 59, 60, 117, 120], a  # 1:57 을 157 로 적은 응답
assert fix_mss(a, 0.0, 120.0) == 0                                         # 두 번 돌려도 그대로
assert fix_mss({"scenes": [{"t": 70}, {"t": 130}]}, 0.0, 120.0) == 0      # 진짜 초로 적은 응답
assert fix_mss({"scenes": [{"t": 50}, {"t": 110}]}, 0.0, 120.0) == 0      # 모호하면 그대로
assert fix_mss({"t": 157}, 60.0, 180.0) == 0 and fix_mss(None, 0.0, 120.0) == 0
print("fix_mss OK")
