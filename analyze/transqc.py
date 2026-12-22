"""transqc — 완성 mp4 에서 '짧은 시간 화면 결함' 후보 시각을 찾는다 (프레임 단위, CPU).

종류
  black   장면 전환의 검은·빈 프레임 1~6장 (평균 밝기가 앞뒤보다 확 낮고 바로 돌아옴)
  flash   0.5초 미만 장면(하드 컷 사이가 3~14프레임). 카드 번쩍·밀기 전환 중 이전 화면 비침 포함
  dip     디졸브·와이프 중 어두운 판(밝기 골짜기 3~15프레임, 검은 정도는 아님)
  pop     확대(느린 변화) 뒤 한 프레임에 앞쪽 화면(6~16프레임 전)으로 튀어 돌아감.
          하드 컷(앵커 좌우·크기 프레이밍 바꾸기)은 뺀다: 직전 4프레임 변화 중앙값 < 튐의 0.1배 이고 직후 3프레임도 < 0.3배
          (2026-12-23 tune-1223, 9편에서 오탐 6개 제거·정답 pop 6개 유지). 시연 창 어두운 빈 판(dip/black)은 그대로 잡는다.
입력: mp4 읽기만. 192x108 흑백으로 줄여 전 프레임 측정 -> <work>/<이름>/g192.npy 캐시.
사용: python analyze/transqc.py VIDEO [--work DIR] [--json out.json]
테스트: python tests/test_transqc.py (합성 정답: 검은 프레임·pop·dip·카드 번쩍·어두운 팝업·하드 컷)
한계: 밀기 전환 중 이전 화면 비침(0.1~0.3초)은 flash 와 구분하지 못한다. 후보이며 사람이 프레임으로 확정.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np

W, H = 192, 108

def probe(video):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=r_frame_rate", "-of", "csv=p=0", str(video)], text=True).strip().split(",")[0]
    a, b = o.split("/")
    return float(a) / float(b)

def decode(video, cache=None):
    if cache and Path(cache).exists():
        return np.load(cache, mmap_mode="r")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "4", "-i", str(video), "-vf", f"scale={W}:{H}:flags=area",
                          "-pix_fmt", "gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    buf = p.stdout.read()
    a = np.frombuffer(buf, np.uint8)[: len(buf) // (W * H) * W * H].reshape(-1, H, W)
    if cache:
        np.save(cache, a)
    return a

def features(g):
    """프레임별 평균 밝기, 표준편차, 이웃 프레임 차이 d[i]=|g[i]-g[i-1]| 평균."""
    n = len(g); mean = np.zeros(n, np.float32); std = np.zeros(n, np.float32); d = np.zeros(n, np.float32)
    for a in range(0, n, 2000):   # 덩어리로 처리(메모리). 이전 프레임 1장을 앞에 붙인다.
        s0 = max(a - 1, 0)
        f = np.asarray(g[s0:a + 2000]).astype(np.float32); o = a - s0
        mean[a:s0 + len(f)] = f[o:].mean((1, 2)); std[a:s0 + len(f)] = f[o:].std((1, 2))
        d[s0 + 1:s0 + len(f)] = np.abs(f[1:] - f[:-1]).mean((1, 2))
    return mean, std, d

def cells(a, b):
    """두 프레임의 3x3 칸별 평균 절대차 (3x3 배열)."""
    d = np.abs(np.asarray(a).astype(np.int16) - np.asarray(b).astype(np.int16)).astype(np.float32)
    return d.reshape(3, H // 3, 3, W // 3).mean((1, 3))

def runs(mask):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j + 1 < n and mask[j + 1]:
                j += 1
            out.append((i, j)); i = j + 1
        else:
            i += 1
    return out

def detect(g, fps=30.0, cut=12.0, minmass=12.0):
    mean, std, d = features(g)
    n = len(g); res = []
    # black: 앞뒤(3프레임 밖) 밝기보다 40 넘게 낮거나 절대 <22 이면서 길이 1~6
    low = mean < 24
    for a, b in runs(low):
        L = b - a + 1
        if L <= 6 and a > 0 and b < n - 1:
            res.append(dict(type="black", f0=a, f1=b, n=L, score=float(mean[a:b + 1].min())))
        elif L > 6 and a > 0 and mean[a - 1] > 60 and mean[a] < 0.65 * mean[a + 1]:   # 어두운 카드 페이드인 첫 프레임(검은 1장)
            res.append(dict(type="black", f0=a, f1=a, n=1, score=float(mean[a])))
    # flash: 움직임 덩어리(d>1.5, 1프레임 틈 허용) 사이에 3~14프레임 정지 구간 -> 짧은 장면. 덩어리 크기=d 합
    ev = runs(d > 1.5)
    merged = []
    for a_, b_ in ev:
        if merged and a_ - merged[-1][1] <= 2:
            merged[-1] = (merged[-1][0], b_)
        else:
            merged.append((a_, b_))
    mass = [float(d[a_:b_ + 1].sum()) for a_, b_ in merged]
    for (a0, b0), (a1, b1), m0, m1 in zip(merged, merged[1:], mass, mass[1:]):
        L = a1 - b0 - 1
        if (3 <= L <= 14 or (L == 2 and min(m0, m1) >= 30)) and min(m0, m1) >= minmass and not (mean[b0 + 1:a1] < 24).all():
            x = np.abs(g[b0 + 1].astype(np.int16) - g[max(a0 - 1, 0)].astype(np.int16)).mean()
            y = np.abs(g[min(b1 + 1, n - 1)].astype(np.int16) - g[max(a0 - 1, 0)].astype(np.int16)).mean()
            ref, mid, aft = g[max(b0 + 1 - 14, 0)], g[(b0 + a1) // 2], g[min(a1 - 1 + 6, n - 1)]
            ca, cb = cells(mid, ref), cells(aft, ref)
            nb = int(((ca > 8) & (cb < 0.4 * ca)).sum())   # 번쩍인 뒤 원래대로 돌아온 칸 수(카드 번쩍 = 3칸 이상)
            res.append(dict(type="flash", f0=b0 + 1, f1=a1 - 1, n=L, score=min(m0, m1), away=float(x), back=float(y), cellback=nb))
    cuts = [i for i in range(1, n) if d[i] > cut]
    # dip: 어두운 판 (밝기 골짜기)
    # 골짜기: mean < min(앞 15프레임 중앙값, 뒤 15프레임 중앙값) - 35, 길이 3~15, 완전 검은 것(<24) 제외
    pre = np.array([np.median(mean[max(0, i - 20):i]) if i else mean[0] for i in range(n)])
    post = np.array([np.median(mean[i + 1:i + 21]) if i + 1 < n else mean[-1] for i in range(n)])
    # 구간 경계 밖 값을 쓰기 위해 구간 단위로 다시 계산
    dark = mean < np.minimum(pre, post) - 35
    for a, b in runs(dark):
        L = b - a + 1
        if 3 <= L <= 15 and a > 20 and b < n - 21:
            lo, hi = np.median(mean[a - 20:a - 2]), np.median(mean[b + 3:b + 21])
            cc = np.corrcoef(np.asarray(g[a - 2]).ravel().astype(np.float32), np.asarray(g[(a + b) // 2]).ravel().astype(np.float32))[0, 1]
            if cc > 0.9:   # 모양이 그대로 어두워짐 = 어두운 팝업(모달), 빈 판이 아님
                continue
            if mean[a:b + 1].min() >= 24 and mean[a:b + 1].mean() < min(lo, hi) - 35:
                res.append(dict(type="dip", f0=a, f1=b, n=L, score=float(min(lo, hi) - mean[a:b + 1].mean())))
    # pop: 정지 상태에서 시작한 부드러운 확대(d 가 0 에서 서서히 커져 8프레임 이상)가 한 프레임에 앞 최대의 1.3배 넘게 튐.
    # 손떨림·얼굴 카메라 컷은 시작이 정지가 아니거나 d 가 갑자기 뛰어서 걸러진다.
    for c in range(16, n):
        if d[c] <= cut:
            continue
        r = d[c - 14:c]
        if r[:3].max() < 1.5 and (r[5:] > 0.9).all() and d[c] > 1.3 * r.max() \
                and all(r[i + 1] <= 2.6 * max(r[i], 1) + 1 for i in range(13)):
            # 하드 컷(카메라 프레이밍 바꾸기): 직전 4프레임 변화 중앙값이 튐의 0.1배 미만(말하는 사람 움직임 정도)이고
            # 바로 뒤 3프레임도 튐의 0.3배 미만으로 가라앉음. 진짜 확대 pop 은 직전까지 확대가 진행 중이라 0.35배 이상
            # (오탐 실측 0.04~0.07: 12-21-07 0:11.9·1:00.90·6:33.03·6:54.6, 12-21-19 0:12.57, 12-25 17:37.43)
            if np.median(r[-4:]) < 0.1 * d[c] and np.median(d[c + 1:c + 4]) < 0.3 * d[c]:
                continue
            m = cells(g[c], g[c - 1])
            if np.median(m) / max(m.mean(), 1e-6) >= 0.7:   # 화면 전체가 고르게 바뀜(확대). 얼굴 움직임은 한쪽만 바뀐다
                res.append(dict(type="pop", f0=c - 1, f1=c, n=1, score=float(d[c])))
    res.sort(key=lambda r: r["f0"])
    return merge(res)

def merge(res):
    """겹치거나 6프레임 안에 붙은 후보를 하나로 묶고 종류를 합친다. tier: A 높음(black·pop·dip), A2 카드·밀기 번쩍(3x3 칸 3개 이상이 번쩍 뒤 되돌아옴), B 중간(되돌아오는 짧은 장면·큰 짧은 장면), C 약함."""
    out = []
    for r in res:
        if out and r["f0"] <= out[-1]["f1"] + 6:
            o = out[-1]
            o["types"] = sorted(set(o["types"]) | {r["type"]}); o["f1"] = max(o["f1"], r["f1"])
            o["n"] = o["f1"] - o["f0"] + 1; o["score"] = max(o["score"], r["score"])
            o["bounce"] = o["bounce"] or (r.get("away", 0) > 12 and r.get("back", 1e9) < 0.4 * r["away"])
            o["away"] = max(o["away"], r.get("away", 0)); o["cellback"] = max(o.get("cellback", 0), r.get("cellback", 0))
        else:
            out.append(dict(r, types=[r["type"]], away=r.get("away", 0), cellback=r.get("cellback", 0),
                            bounce=r.get("away", 0) > 12 and r.get("back", 1e9) < 0.4 * r.get("away", 0)))
    for o in out:
        t = o["types"]
        o["tier"] = "A" if {"black", "pop", "dip"} & set(t) else ("A2" if o["cellback"] >= 3 else "B" if o["bounce"] or (o["away"] >= 60 and o["n"] <= 14) else "C")
        o["type"] = "+".join(t)
        o.pop("back", None)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--work", default="."); ap.add_argument("--json")
    ap.add_argument("--cut", type=float, default=12.0)
    a = ap.parse_args()
    v = Path(a.video); w = Path(a.work) / v.stem; w.mkdir(parents=True, exist_ok=True)
    fps = probe(v); g = decode(v, w / "g192.npy")
    res = detect(g, fps, a.cut)
    for r in res:
        r["t0"] = round(r["f0"] / fps, 2); r["t1"] = round((r["f1"] + 1) / fps, 2)
    out = Path(a.json) if a.json else w / "transqc.json"
    out.write_text(json.dumps(dict(video=str(v), fps=fps, frames=len(g), candidates=res), ensure_ascii=False, indent=1), encoding="utf-8")
    for r in res:
        print(f'{r["tier"]} {r["type"]:10s} f{r["f0"]}-{r["f1"]} {int(r["t0"]//60)}:{r["t0"]%60:05.2f} n={r["n"]} score={r["score"]:.1f}')
    print(len(res), "candidates ->", out)

if __name__ == "__main__":
    main()
