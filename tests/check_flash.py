"""1프레임 튐 검사: 연속 두 프레임 차이가 둘 다 크면 실패 — 바뀌었다가 바로 되돌아감(batch2 QC #1)이든,
진짜 컷 1프레임 전에 화면이 먼저 바뀜(batch2 QC #A: 확대가 컷보다 1프레임 먼저 풀림)이든. 진짜 컷은 한 번만 크게 바뀐다.
한 번만 바뀌어도 잡는 것 = 계단: 화면 전체가 한 방향으로 밝기만 바뀌고(흐림+어둡게가 한 프레임에 켜짐·꺼짐, 질문 카드 74개판
t0+0.3초: 평균 밝기 변화의 93%가 한 프레임) 앞뒤 ±9프레임 밝기 변화의 80% 이상이 그 한 프레임에 몰림. 고른 페이드는 ≤36%,
punch 끝 0.08초 암전은 63% 라 통과. 다른 장면으로 가는 컷은 밝기가 한 방향으로만 바뀌지 않아서, 검은·흰 단색 화면과의 컷은 단색이라 빠진다.
python tests/check_flash.py <영상.mp4> [시작프레임 길이]   — batch2 QC #1(xfade 컷 직전 새 컷 1프레임) 재발 방지용.
vlab cutqc 는 이 튐을 하드 변화로 잡지 못했다(2026-12-08 QC)."""
import subprocess, sys
import numpy as np


def flashes(path, start=0, n=None, k=4.0):
    # 한 프레임씩 읽는다: 전체를 메모리에 올리면 4분 영상도 2GB 를 쓴다. passthrough = 프레임 번호를 vlab 과 맞춘다
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-fps_mode", "passthrough", "-vf", "scale=192:108",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    d, d2, a, b, i = [], [], None, None, 0  # d[i] = |f[i+1]-f[i]|, d2[i] = |f[i+2]-f[i]|
    m, sd = [], []                           # 프레임 평균 밝기·표준편차 (계단 검사)
    while len(raw := p.stdout.read(192 * 108)) == 192 * 108:
        if i >= start and (n is None or i < start + n):
            f = np.frombuffer(raw, np.uint8).astype(np.float32)
            m.append(f.mean()); sd.append(f.std())
            if b is not None:
                d.append(np.abs(f - b).mean())
            if a is not None:
                d2.append(np.abs(f - a).mean())
            a, b = b, f
        i += 1
    if p.wait():
        raise RuntimeError(f"ffmpeg 디코드 실패: {path}")
    d = np.array(d)
    if len(d) < 2:
        return []
    big = d > max(k * np.median(d), 8.0)
    q, e = np.r_[False, big, False], np.r_[0, d, 0]
    out = []
    for i in range(len(d) - 1):
        if not (big[i] and big[i + 1]):
            continue
        r = d2[i] / (d[i] + d[i + 1])                             # 1 = i+1 이 i 와 i+2 의 중간(디졸브), 0 = 되돌아감
        if max(e[i], e[i + 3]) >= 0.5 * min(d[i], d[i + 1]):      # 앞뒤도 비슷하게 크면 확대·이동·검은 화면 거치는 페이드 (7편 8270: 7.1·8.5·8.8·7.4, T0065)
            continue
        flash = r < 0.25                                          # 바뀌었다가 바로 되돌아감 (QC #1)
        step = not q[i] and not q[i + 3] and r < 0.85    # 앞뒤 조용한데 2번 연달아 바뀜, 중간 그림 아님 (QC #A)
        if flash or step:
            out.append(start + i + 1)
    dm = np.diff(m)                                               # dm[i] 은 d[i] 와 같은 프레임 쌍
    for i in np.flatnonzero(big & (np.abs(dm) >= 20) & (np.abs(dm) >= 0.8 * d)):
        share = abs(dm[i]) / np.abs(dm[max(0, i - 9):i + 10]).sum()
        if share >= 0.8 and min(sd[i], sd[i + 1]) >= 5:          # 단색(검은·흰 화면)과의 컷은 계단 아님
            out.append(start + int(i) + 1)
    return sorted(set(out))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    bad = flashes(a[0], *(int(x) for x in a[1:3]))
    print(f"{a[0]}: 1프레임 튐·계단 {bad or '없음'}")
    sys.exit(1 if bad else 0)
