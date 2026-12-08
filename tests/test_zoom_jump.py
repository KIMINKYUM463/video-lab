"""확대 컷 뒤 점프 컷 검사(check_video.zoom_jumps, T0076). 실행: python tests/test_zoom_jump.py
7편 v2 실측 cuts 모양: 전면 컷(면적 0.46) 9프레임 뒤 점프(0.12)는 잡고, 0.4초 넘게 떨어진 점프·자막 교체(0.05)는 안 잡는다."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "scripts")]
from check_video import zoom_jumps

c = lambda f, area: {"frame": f, "t": round(f / 30, 3), "area": area}
cuts = [c(771, 0.457), c(780, 0.119),    # 26.00초: 잡음
        c(2000, 0.47), c(2004, 0.049),   # 자막 교체: 안 잡음
        c(3000, 0.5), c(3013, 0.13),     # 13프레임(0.43초) 뒤: 안 잡음
        c(4000, 0.5), c(4005, 0.45)]     # 전면 컷 두 개: short_shots 몫
got = zoom_jumps(cuts, 30)
assert got == [(25.7, 9)], got
print("zoom jump ok", got)
