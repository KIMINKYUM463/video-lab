"""진단 리포트용 근거 구간 뽑기 (vlab 측정 결과만 읽는다).

python analyze/evidence.py <이름> [--top 6]   (이름 = ../lab-work/ 아래 폴더명)
출력: 정지 최장 구간, 긴 무음과 그 앞뒤 단어, 급격한 소리 시작, 분당 화면 변화(전면/부분).
"""
import argparse, json
from pathlib import Path
import numpy as np

WORK = Path(__file__).resolve().parents[2] / "lab-work"


def still_runs(t, diff, thr=0.5):
    """diff<thr 가 이어지는 구간 [(t0, t1)] 길이 내림차순."""
    runs, start = [], None
    for ti, still in zip(t, diff < thr):
        if still and start is None:
            start = ti
        elif not still and start is not None:
            runs.append((start, ti)); start = None
    if start is not None:
        runs.append((start, t[-1]))
    return sorted(runs, key=lambda r: r[0] - r[1])


def words_near(ws, t0, t1, n=4):
    before = " ".join([w["w"] for w in ws if w["t1"] <= t0 + 0.05][-n:])
    after = " ".join([w["w"] for w in ws if w["t0"] >= t1 - 0.05][:n])
    return before, after


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("--top", type=int, default=6)
    a = ap.parse_args()
    d = WORK / a.name
    csv = np.loadtxt(d / "frame_diff.csv", delimiter=",", skiprows=1)
    t, diff, area = csv[:, 1], csv[:, 2], csv[:, 3]
    au = json.loads((d / "audio.json").read_text(encoding="utf-8"))
    fr = json.loads((d / "frames.json").read_text(encoding="utf-8"))
    wp = d / "words.json"
    ws = [w for s in json.loads(wp.read_text(encoding="utf-8"))["segments"] for w in s["words"]] if wp.exists() else []

    print(f"## {a.name}\n### 정지 최장 구간 (diff<0.5)")
    for t0, t1 in still_runs(t, diff)[:a.top]:
        print(f"- {mmss(t0)}–{mmss(t1)} ({t1 - t0:.1f}s)")
    print("### 긴 무음 (앞 단어 | 뒤 단어)")
    for s in sorted(au["silences"], key=lambda s: -s["ms"])[:a.top]:
        b, f = words_near(ws, s["t0"], s["t1"])
        print(f"- {mmss(s['t0'])} {s['ms']}ms : …{b} | {f}…")
    print(f"### 급격한 소리 시작 {len(au['abrupt'])}건 (앞 {a.top}건)")
    for x in au["abrupt"][:a.top]:
        print(f"- {mmss(x['t'])} {x['kind']} {x['from_db']}→{x['to_db']} dB")
    cuts = fr["cuts"]
    full = [c for c in cuts if c["area"] >= 0.3]
    print(f"### 화면 변화: 하드 {len(cuts)} / 전면(area≥0.3) {len(full)} / 부분 {len(cuts) - len(full)}")
    mins = int(t[-1] // 60) + 1
    hist_all = np.bincount([int(c["t"] // 60) for c in cuts], minlength=mins)
    hist_full = np.bincount([int(c["t"] // 60) for c in full], minlength=mins)
    print("분: " + " ".join(f"{i}:{x}/{y}" for i, (x, y) in enumerate(zip(hist_all, hist_full))) + "  (하드/전면)")


if __name__ == "__main__":
    main()
