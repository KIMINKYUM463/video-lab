"""analyze/evidence.py 정지 구간·단어 찾기 자기검증 (합성 정답)."""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analyze"))
from evidence import still_runs, words_near

t = np.arange(0, 10, 0.5)
diff = np.ones_like(t)
diff[2:6] = 0.1      # 1.0~3.0 정지 (2.0s)
diff[10:13] = 0.1    # 5.0~6.5 정지 (1.5s)
diff[18:] = 0.1      # 9.0~끝(9.5) 정지
runs = still_runs(t, diff)
assert runs[0] == (1.0, 3.0), runs
assert runs[1] == (5.0, 6.5), runs
assert runs[2] == (9.0, 9.5), runs

ws = [{"w": "가", "t0": 0, "t1": 0.5}, {"w": "나.", "t0": 0.6, "t1": 1.0}, {"w": "다", "t0": 1.5, "t1": 2.0}]
assert words_near(ws, 1.0, 1.5) == ("가 나.", "다")
print("test_evidence OK")
