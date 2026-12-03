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
