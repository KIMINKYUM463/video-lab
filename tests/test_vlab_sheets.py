"""컷 시트의 3번째 칸이 컷 프레임인지 (시작 시각 != 0, 29.97/23.976, VFR 합성 영상). 실행: python tests/test_vlab_sheets.py"""
import os, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analyze"))
tmp = Path(tempfile.mkdtemp()); os.environ["VLAB_WORK"] = str(tmp / "work")
import vlab
# 매 11프레임마다 밝기가 뒤집히는 영상 (하드컷 = 프레임 11,22,...) + 각 프레임에 약한 무늬
GEQ = "geq=lum='if(mod(floor(N/11)\\,2)\\,215\\,40)+8*sin(X/9+N)':cb=128:cr=128"
CASES = {  # 이름: (입력 fps, 추가 옵션, 출력 옵션)
    "ntsc2997_start0": ("30000/1001", [], []),
    "film23976_start0": ("24000/1001", [], []),
    "ntsc2997_start_0.5": ("30000/1001", [], ["-output_ts_offset", "0.5"]),
    "vfr_dropped": ("30000/1001", [], ["-vf", "select='not(eq(mod(n\\,7)\\,3))'", "-fps_mode", "vfr"]),
}
def sheet_gaps(video, d):
    ev = vlab.frames(video, sheets=8)
    out = []
    for c in sorted(ev["cuts"], key=lambda c: -c["diff"])[:8]:
        p = Path(vlab.out_dir(video)) / "sheets" / f"cut_{c['frame']:06d}.png"
        im = cv2.imdecode(np.fromfile(str(p), np.uint8), 0); tw = im.shape[1] // 6
        t = [im[2:-2, i*tw+2:(i+1)*tw-2].astype(int) for i in range(6)]
        out.append(int(np.argmax([np.abs(t[i]-t[i+1]).mean() for i in range(5)])))
    return out
bad = 0
for name, (fps, pre, post) in CASES.items():
    v = tmp / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=160x90:r={fps}:d=40", "-vf", GEQ, *post,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "50", "-bf", "2", str(v)], check=True)
    g = sheet_gaps(v, tmp)
    print(name, "tile gaps (1=정상):", g)
    bad += sum(x != 1 for x in g)
# 디코딩 중단 경고: 정상 영상은 조용, 예상 프레임 수가 크게 다르면 경고 + decode_incomplete
import io, contextlib
v = tmp / "ntsc2997_start0.mp4"
assert vlab.frames(v, sheets=0)["summary"]["decode_incomplete"] is False
_p = vlab.probe
vlab.probe = lambda x: {**_p(x), "frames_est": _p(x)["frames_est"] * 2}
err = io.StringIO()
with contextlib.redirect_stderr(err):
    s = vlab.frames(v, sheets=0)["summary"]
vlab.probe = _p
assert s["decode_incomplete"] is True and "WARNING" in err.getvalue(), err.getvalue()
assert bad == 0, f"{bad} 개 시트가 컷 칸이 아님"
print("OK")
