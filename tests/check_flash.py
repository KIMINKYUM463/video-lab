"""1프레임 튐 검사: 연속 두 프레임 차이가 둘 다 크면 실패 — 바뀌었다가 바로 되돌아감(batch2 QC #1)이든,
진짜 컷 1프레임 전에 화면이 먼저 바뀜(batch2 QC #A: 확대가 컷보다 1프레임 먼저 풀림)이든. 진짜 컷은 한 번만 크게 바뀐다.
python tests/check_flash.py <영상.mp4> [시작프레임 길이]   — batch2 QC #1(xfade 컷 직전 새 컷 1프레임) 재발 방지용.
vlab cutqc 는 이 튐을 하드 변화로 잡지 못했다(2026-12-08 QC)."""
import subprocess, sys
import numpy as np


def flashes(path, start=0, n=None, k=4.0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=192:108", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, 108, 192).astype(np.float32)
    f = f[start:start + n] if n else f[start:]
    d = np.abs(np.diff(f, axis=0)).mean((1, 2))
    big = d > max(k * np.median(d), 8.0)
    q = np.r_[False, big, False]
    out = []
    for i in range(len(d) - 1):
        if not (big[i] and big[i + 1]):
            continue
        r = np.abs(f[i + 2] - f[i]).mean() / (d[i] + d[i + 1])  # 1 = i+1 이 i 와 i+2 의 중간(디졸브), 0 = 되돌아감
        flash = r < 0.25                                          # 바뀌었다가 바로 되돌아감 (QC #1)
        step = not q[i] and not q[i + 3] and r < 0.85             # 앞뒤 조용한데 2번 연달아 바뀜, 중간 그림 아님 (QC #A)
        if flash or step:
            out.append(start + i + 1)
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    bad = flashes(a[0], *(int(x) for x in a[1:3]))
    print(f"{a[0]}: 1프레임 튐 {bad or '없음'}")
    sys.exit(1 if bad else 0)
