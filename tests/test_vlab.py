"""합성 영상으로 vlab 측정이 정답을 맞히는지 확인. 실행: python tests/test_vlab.py"""
import os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analyze"))
tmp = Path(tempfile.mkdtemp())
os.environ["VLAB_WORK"] = str(tmp / "work")
import importlib, vlab
importlib.reload(vlab)

# 0~2s 빨강, 2~4s 파랑 (프레임 60에서 하드컷). 소리: 0.5~1.5s 사인파가 1.5s에서 뚝 끊김, 2.5~3.5s 페이드아웃(자연 감쇠).
v = tmp / "synth.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y",
                "-f", "lavfi", "-i", "color=red:s=320x180:r=30:d=2", "-f", "lavfi", "-i", "color=blue:s=320x180:r=30:d=2",
                "-f", "lavfi", "-i", "sine=f=440:d=4:sample_rate=48000",
                "-filter_complex", "[0][1]concat=n=2:v=1[v];[2]volume='if(between(t,0.5,1.5),0.5,if(between(t,2.5,3.5),0.5*(3.5-t),0))':eval=frame[a]",
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", str(v).replace(".mp4", ".mkv")], check=True)
v = Path(str(v).replace(".mp4", ".mkv"))

ev = vlab.frames(v, sheets=1)
assert [c["frame"] for c in ev["cuts"]] == [60], ev["cuts"]
assert (Path(os.environ["VLAB_WORK"]) / "synth" / "sheets" / "cut_000060.png").exists()

au = vlab.audio(v)
ends = [a["t"] for a in au["abrupt"] if a["kind"] == "abrupt_end"]
assert any(abs(t - 1.5) < 0.03 for t in ends), au["abrupt"]
assert not any(2.6 < t < 3.6 for t in ends), "자연 페이드는 끊김으로 잡히면 안 됨"
assert au["integrated_lufs"] is not None
print("synthetic ok", ev["cuts"], ends, au["integrated_lufs"])

# 실제 영상 회귀 벤치마크: explainer 렌더 결과 + plan 의 장면 길이 = 정답. 파일이 있는 PC에서만 돈다.
import json, numpy as np
root = Path(__file__).resolve().parents[2]
vid, plan = root / "explainer/out/wingsfarm-e20.voiced.mp4", root / "explainer/plans/wingsfarm-e20.voiced.json"
if vid.exists() and plan.exists():
    b = np.cumsum([s["dur"] for s in json.loads(plan.read_text(encoding="utf-8"))["scenes"]])[:-1]
    cuts = vlab.frames(vid, sheets=0)["cuts"]
    recall = sum(any(abs(c["t"] - t) <= 0.1 for c in cuts) for t in b) / len(b)
    assert recall >= 0.95, recall  # 2026-12-04 기준 30/31
    print(f"benchmark ok: scene boundary recall {recall:.3f} ({len(b)} boundaries)")
else:
    print("benchmark skipped (영상 없음)")
