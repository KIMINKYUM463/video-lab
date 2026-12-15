"""말 사이 쉼 줄이기: 단어 시각(STT)이 아니라 파형 에너지로 말끝·말시작을 찾아 자른다 (T0049·T0029·T0045).

python engine/pause_trim.py <입력 영상/음성> <출력.wav> [--start 초 --end 초]   → 줄인 소리 + <출력>.edl.json. 입력은 읽기만.
편집 코드에서: edl = trim(x, sr, a, b) → 조각 [(시작, 끝)] 을 영상·소리에 같이 쓰고, 소리는 render(x, sr, edl) 로 잇는다.
단어 시각 하나를 실제 발화 시작/끝으로 옮길 때: snap(quiet_runs(x, sr), t, "start" | "end").

반드시 배경음악을 섞기 전 목소리 트랙에 쓴다. 음악이 크면 쉼을 못 찾아 안 자르고, 작으면 자르지만 음악 박자가 튄다.
shortcut: 소리만 본다. 말 없이 화면만 움직이는 시연 구간은 구분 못 하므로 그런 구간은 a, b 로 빼고 부른다.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analyze"))
import vlab

HOP = 0.01
DROP = 35          # 말소리 레벨보다 이만큼 작으면 쉼
TAIL, HEAD = 0.06, 0.04  # 말끝 뒤 / 말시작 앞에 최소로 남기는 여유 (어미는 감쇠가 길어 뒤가 더 길다)
XFADE = 0.015


def quiet_runs(x, sr, min_len=0.05):
    """쉼 구간 [(말끝, 다음 말시작)] 초. 화자마다 크기가 달라 말소리 레벨은 앞뒤 3초에서 잰다."""
    mono = x if x.ndim == 1 else x.mean(1)
    db, _ = vlab.rms_db(mono, sr)
    if not len(db):
        return []
    # 긴 쉼 속에서 기준이 잡음까지 내려가지 않게 소리가 있는 프레임만 재고, 없는 곳은 양옆 값으로 잇는다
    act = np.where(db > np.percentile(db, 90) - 30)[0]
    mid = np.arange(0, len(db), 10)
    lo, hi = np.searchsorted(act, mid - 300), np.searchsorted(act, mid + 300)
    ok = np.where(hi - lo >= 30)[0]
    if not len(ok):
        return []
    speech = np.interp(np.arange(len(db)), mid[ok], [np.percentile(db[act[lo[i]:hi[i]]], 90) for i in ok])
    edge = np.diff(np.r_[0, (db < speech - DROP).astype(int), 0])
    runs = zip(np.where(edge == 1)[0] * HOP, np.where(edge == -1)[0] * HOP)
    return [(float(s), float(e)) for s, e in runs if e - s >= min_len - 1e-9]


def trim(x, sr, a=0.0, b=None, max_gap=0.45, keep=0.3):
    """[a, b) 안에서 max_gap 초가 넘는 쉼을 keep 초로 줄인 조각들. 이보다 짧은 쉼은 그대로 둔다."""
    if not TAIL + HEAD <= keep <= max_gap:
        raise ValueError(f"keep 은 {TAIL + HEAD:.2f} 이상, max_gap 이하여야 한다")
    b = len(x) / sr if b is None else b
    tail = TAIL + (keep - TAIL - HEAD) * 0.6
    edl, cur = [], a
    for s, e in quiet_runs(x, sr):
        if s > a and e < b and e - s > max_gap:
            edl.append((cur, s + tail))
            cur = e - (keep - tail)
    edl.append((cur, b))
    return [(round(s, 3), round(e, 3)) for s, e in edl]


def render(x, sr, edl):
    """조각을 잇는다. 길이는 조각 합과 같고(화면과 안 밀림), 원본에서 이어지는 조각 사이에는 페이드를 넣지 않는다."""
    idx = [(round(s * sr), round(e * sr)) for s, e in edl]
    out = np.concatenate([x[s:e] for s, e in idx]).astype(np.float32)
    h, pos = int(XFADE * sr / 2), 0
    for (s0, e0), (s1, e1) in zip(idx, idx[1:]):
        pos += e0 - s0
        n = min(h, e0 - s0, e1 - s1, s1, len(x) - e0)
        if e0 == s1 or n <= 0:
            continue
        r = np.linspace(0, np.pi / 2, 2 * n, dtype=np.float32)
        r = r if x.ndim == 1 else r[:, None]
        # 잘려 나간 쪽 소리를 n 샘플씩 빌려 겹친다
        out[pos - n:pos + n] = x[e0 - n:e0 + n] * np.cos(r) + x[s1 - n:s1 + n] * np.sin(r)
    return out


def snap(runs, t, kind, before=0.15, after=0.45):
    """STT 시각 t 를 파형의 말시작(start)/말끝(end)으로 옮긴다. runs = quiet_runs(x, sr). 근처에 쉼이 없으면(말이 이어지면) None."""
    k = 1 if kind == "start" else 0
    near = [r[k] for r in runs if t - before <= r[k] <= t + after]
    return min(near, key=lambda v: abs(v - t)) if near else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--start", type=float, default=0.0); p.add_argument("--end", type=float)
    o = p.parse_args()
    if Path(o.src).resolve() == Path(o.dst).resolve():
        sys.exit("입력과 출력이 같은 파일이다")
    sr = 48000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", o.src, "-vn", "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2)
    edl = trim(x, sr, o.start, o.end)
    y = render(x, sr, edl)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-", o.dst], input=y.tobytes(), check=True)
    Path(o.dst).with_suffix(".edl.json").write_text(json.dumps(
        [{"src_in": s, "src_out": e, "reason": "쉼 줄임" if i + 1 < len(edl) else "끝"} for i, (s, e) in enumerate(edl)],
        ensure_ascii=False, indent=1), encoding="utf-8")
    total = (o.end or len(x) / sr) - o.start
    print(f"쉼 {len(edl) - 1}곳 줄임, {total:.1f}s → {len(y) / sr:.1f}s")
    if len(edl) == 1:
        print("줄일 쉼이 없다. 말 사이에 쉼이 들리는데도 0곳이면 배경음이 깔린 소리다: 목소리 트랙으로 다시 한다.")


if __name__ == "__main__":
    main()
