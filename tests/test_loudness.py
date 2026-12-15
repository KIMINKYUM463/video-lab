"""engine/loudness.py 자기검증: 작고 피크 있는 합성 소리(-30 LUFS 근처)를 -16±1 LUFS, TP<=-1.5 로 맞추는지."""
import subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "engine"))
import loudness

with tempfile.TemporaryDirectory() as d:
    src, dst = Path(d) / "src.m4a", Path(d) / "dst.m4a"
    # 말 대신: 조용한 톤 + 1초마다 짧은 큰 클릭(피크) → 선형 이득만으로는 클리핑되는 조건
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "aevalsrc='0.03*sin(2*PI*220*t)*(1+0.5*sin(2*PI*3*t))+0.8*lt(mod(t\\,1)\\,0.003)':s=48000:d=20",
                    "-c:a", "aac", "-b:a", "192k", str(src)], check=True)
    before = loudness.measure(src)
    r = loudness.fix(src, dst)
    print("before", before, "after", r)
    assert before["integrated_lufs"] < -25, before
    assert r["ok"], r
    # 천장이 목표보다 한참 낮으면 말 피크를 헛되이 누른다 (T0040: 고정 천장 0.65 에서 TP -3.5, 목표 -1.5)
    assert r["true_peak_dbtp"] >= loudness.PRESET["targets"]["true_peak_max_dbtp"] - 1, r
    # 리미터 지연(alimiter 기본 5ms)이 남으면 영상보다 소리가 늦는다 (T0037 QC 에서 239표본 실측)
    import numpy as np
    pcm = lambda p: np.abs(np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-f", "f32le", "-"],
                                                         capture_output=True).stdout, np.float32))
    a, b = pcm(src), pcm(dst)
    onset = lambda x: int(np.argmax(x[24000:72000] > 0.9 * x[24000:72000].max()))  # 1.0s 클릭 (이득 올라간 톤보다 큼)
    lag = onset(b) - onset(a)
    print("click lag samples", lag)
    assert abs(lag) <= 24, lag  # 0.5ms 이내
print("test_loudness OK")
