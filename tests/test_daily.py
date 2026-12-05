"""매일 분석의 안전장치 확인 (네트워크·Claude 안 씀). 실행: python tests/test_daily.py"""
import subprocess, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))
import daily, lab

for line, want in [("https://www.youtube.com/watch?v=-lGhkA_h3tU&t=3s", "-lGhkA_h3tU"), ("https://youtu.be/dmBfiGigRfY?si=x", "dmBfiGigRfY"),
                   ("8qv3rGJazRw  위너스스토리", "8qv3rGJazRw"), ("# 설명 줄", None), ("", None)]:
    assert daily.video_id(line) == want, (line, daily.video_id(line))

tmp = Path(tempfile.mkdtemp())
lab.STATE, daily.REFS = tmp / "state", tmp / "refs"
calls = []
def fake(cmd, **k):
    calls.append(cmd)
    return SimpleNamespace(stderr="ERROR: Sign in to confirm you're not a bot.", stdout="", returncode=1)
real, subprocess.run = subprocess.run, fake
daily.shutil.disk_usage = lambda p: SimpleNamespace(free=100e9)
try:
    for want_calls in (1, 1):  # 두 번째는 차단 표시 때문에 유튜브에 요청조차 하지 않아야 한다
        try:
            daily.measure("8qv3rGJazRw"); raise AssertionError("차단인데 계속함")
        except daily.Stop:
            pass
        assert len(calls) == want_calls, calls
    assert (lab.STATE / "YT_BLOCKED").exists()
finally:
    subprocess.run = real
print("daily ok")
