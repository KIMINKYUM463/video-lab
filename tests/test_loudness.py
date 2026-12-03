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
print("test_loudness OK")
