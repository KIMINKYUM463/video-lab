"""첫 2분 편집 지표와 조회수의 관계 (기존 측정값만, 다운로드·Gemini 호출 없음).

python research/scripts/hook_stats_1216.py           측정값 모으기 + 통계 → 표 출력, rows.csv 저장
python research/scripts/hook_stats_1216.py --cached  지난번에 모은 rows.json 으로 통계만
python research/scripts/hook_stats_1216.py --test    정답을 심은 합성 자료로 통계 함수 자기검사

결과 변수 = log10(조회수). 업로드 후 날수·영상 길이를 공변량으로 빼고,
 within  = 같은 채널(3편 이상) 안에서만 비교 (구독자 수·채널 주제는 저절로 상쇄)
 between = 채널 평균끼리 비교 (구독자 수도 공변량)
두 비교는 서로 겹치지 않는 변동을 쓰므로 방향이 같으면 서로 확인해 준다. 상관이지 인과가 아니다.
"""
import bisect, csv, json, re, sys
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from hook_structure import opening, first_gfx

WORK = Path(__file__).resolve().parents[3] / "lab-work"
REFS = Path("D:/video-lab-work/refs")
OUT = Path("D:/video-lab-work/night1216/viewer-psychology")
MIN_AGE = 7  # 일. 올린 지 얼마 안 된 영상은 조회수가 아직 뜻이 없다
CAP = 120.0  # 분석 창(초). 안 나온 사건은 이 값으로 둔다
NUM = r"(?:\d[\d,.]*|[일이삼사오육칠팔구몇수]*[십백천만억]+)"
MONEY = re.compile(rf"{NUM}\s*(?:[십백천]\s*)?(?:(?:만|억)\s*(?:{NUM}\s*)?(?:[십백천]?만\s*)?)?(?:원|불|달러)(?!래|인|하|더)|\d[\d,.]*\s*억|[몇수]\s?억|월\s*{NUM}\s*(?:천|백)?\s*만?(?=\s|$|[.,?!])|\d\s*천\s*만")
QUEST = re.compile(r"\?|(?:까요|나요|가요|니까|은데요)[\s.]*$")
FRONT, SIDE = (cv2.CascadeClassifier(cv2.data.haarcascades + f"haarcascade_{n}.xml") for n in ("frontalface_alt2", "profileface"))


def jload(p):
    return json.loads(p.read_text(encoding="utf-8"))


def faces(grid):
    """grid.jpg(5초 간격 6x4칸) 칸마다 가장 큰 얼굴(정면·좌우 옆) 높이/화면 높이. 없으면 0."""
    im = cv2.imdecode(np.fromfile(str(grid), np.uint8), cv2.IMREAD_GRAYSCALE)  # 한글 경로라 imread 불가
    h, w = im.shape[0] // 4, im.shape[1] // 6
    out = []
    for i in range(24):
        t = cv2.resize(im[i // 6 * h:(i // 6 + 1) * h, i % 6 * w:(i % 6 + 1) * w], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        f = [b for m, x, n in ((FRONT, t, 10), (SIDE, t, 8), (SIDE, cv2.flip(t, 1), 8)) for b in m.detectMultiScale(x, 1.05, n, minSize=(50, 50))]
        out.append(max((b[3] for b in f), default=0) / (2 * h))
    return np.array(out)


def spoken(ws):
    """단어들을 이어 붙인 글과, 글자 위치 → 그 단어 시작 시각 함수"""
    text, pos = "", []
    for w in ws:
        x = w["w"].strip()
        text = text[:-1] if re.match(r"[,.]\d", x) else text  # Whisper 가 "1 ,800만" 으로 떼어 놓은 숫자를 붙인다
        pos.append(len(text)); text += x + " "
    return text, lambda i: ws[bisect.bisect(pos, i) - 1]["t0"]


def gap_stats(cuts, a, b):
    iv = np.diff([a] + [t for t in cuts if a < t < b] + [b])
    return float(iv.max())


def measure(vid, info):
    d = WORK / vid
    fr, words = jload(d / "frames.json")["cuts"], jload(d / "words.json")
    dur = info["duration"]
    ws = [w for s in words["segments"] for w in s["words"] if w["t0"] < CAP]
    cuts, full = [c["t"] for c in fr], [c["t"] for c in fr if c["area"] >= 0.3]
    rate = lambda ts, a, b: sum(a <= t < b for t in ts) / (b - a) * 10
    fps = jload(d / "probe.json")["fps"]
    diff = np.loadtxt(d / "frame_diff.csv", delimiter=",", skiprows=1, usecols=2, max_rows=int(CAP * fps))
    text, at = spoken(ws)
    first = lambda rx: next((at(m.start()) for m in re.finditer(rx, text)), CAP)
    money = [at(m.start()) for m in MONEY.finditer(text)]
    sents = [(s["t0"], s["text"]) for s in words["segments"] if s["t0"] < CAP]
    quest = [w["t1"] for w in ws if QUEST.search(w["w"].strip())]
    w30 = [w for w in ws if w["t0"] < 30]
    pauses = [b["t0"] - a["t1"] for a, b in zip(w30, w30[1:])]
    syl = sum(len(re.findall("[가-힣]", w["w"])) for w in w30)
    figs = lambda t: {x for x in (re.sub(r"[,\s]", "", m) for m in re.findall(r"\d[\d,]*\s*[십백천만억%]*", t)) if len(x) > 1}  # 5,900만 = 5900만
    tnum, snum = figs(info["title"]), figs(spoken(w30)[0])
    sil = [s for s in jload(d / "audio.json")["silences"] if s["t0"] < 0.05]
    r = {
        "변화/10s 0-5s": rate(cuts, 0, 5), "변화/10s 0-10s": rate(cuts, 0, 10), "변화/10s 0-30s": rate(cuts, 0, 30),
        "변화/10s 30-120s": rate(cuts, 30, 120), "큰 변화/10s 0-30s": rate(full, 0, 30), "큰 변화/10s 30-120s": rate(full, 30, 120),
        "첫 화면 변화(s)": min([t for t in cuts if t > 0.1], default=CAP),
        "변화 없는 최장 0-30s(s)": gap_stats(cuts, 0, 30), "변화 없는 최장 30-120s(s)": gap_stats(cuts, 30, 120),
        "앞쏠림(0-30 − 30-120)": rate(cuts, 0, 30) - rate(cuts, 30, 120),
        "움직인 프레임 비율 0-30s": float((diff[:int(30 * fps)] >= 0.5).mean()),
        "첫 숫자(s)": first(r"\d"), "첫 금액(s)": min(money, default=CAP), "금액 횟수 0-30s": sum(t < 30 for t in money),
        "첫 질문(s)": min(quest, default=CAP), "질문 횟수 0-30s": sum(t < 30 for t in quest),
        "제목 숫자를 30초 안에 말함": float(bool(tnum & snum)) if tnum else None,
        "음절/초 0-30s": syl / 30, "가장 긴 말 쉼 0-30s(s)": max(pauses, default=30.0),
        "_첫단어": ws[0]["t0"] if ws else None, "_처음무음ms": sil[0]["ms"] if sil else 0,
    }
    if (d / "grid.jpg").exists():
        f = faces(d / "grid.jpg")
        r |= {"첫 화면에 얼굴": float(f[0] > 0), "얼굴 칸 비율 0-30s": float((f[:7] > 0).mean()), "얼굴 칸 비율 30-120s": float((f[7:] > 0).mean()),
              "얼굴 크기(높이비, 중앙)": float(np.median(f[f > 0])) if (f > 0).any() else None}
    return r


def gemini(vid):
    """Gemini 설명에서 온 지표. 첫 자료화면은 60초에서 자른다: 1분 57초를 157 로 적던 버그(2026-12-16 수정, RH6ixtc2WOM 은 복구 불가)에 흔들리지 않게"""
    r, g = {}, WORK / vid / "gemini_0.0-120.0.json"
    res = jload(g).get("result") if g.exists() else None
    if isinstance(res, dict) and "hook_structure" in res:
        op, gfx = opening(res), first_gfx(res)
        every = json.dumps(res["scenes"], ensure_ascii=False) + res["hook_structure"]
        r |= {"G 결과 먼저": float(op == "result"), "G 질문 먼저": float(op == "question"), "G 예고 먼저": float(op == "teaser"),
              "G 첫 자료화면(s, 60 상한)": min(60.0 if gfx is None else gfx, 60.0), "G 예고 뒤 본편 구분": float(bool(re.search("본편|범퍼|타이틀 ?(?:카드|시퀀스|로고)|로고", every)))}
    return r


def load():
    """얼굴 찾기가 편당 CPU 10~15초라 프로세스 3개로 나눈다 (366편에 30분~1시간)"""
    cv2.setNumThreads(1); rows = []
    with Pool(3, cv2.setNumThreads, (1,)) as pool:
        for i, r in enumerate(pool.imap(row, sorted(REFS.glob("*.info.json")), chunksize=4), 1):
            rows += [r] if r else []
            if i % 40 == 0:
                print(f"{i}편 읽음", file=sys.stderr, flush=True)
    return rows


def row(p):
    j = jload(p); v = j["id"]
    if not all((WORK / v / f).exists() for f in ("frames.json", "words.json", "audio.json", "probe.json", "frame_diff.csv")):
        return None
    hm = [(h["start_time"], h["value"]) for h in j.get("heatmap") or []]
    early, rest = [x for t, x in hm if 10 <= t < CAP], [x for t, x in hm if CAP <= t < .9 * j["duration"]]
    return {"id": v, "ch": j["channel_id"], "channel": j["channel"], "views": j["view_count"], "subs": j.get("channel_follower_count"),
            "age": (j["epoch"] - j["timestamp"]) / 86400, "dur": j["duration"],
            "replay": float(np.log10((np.mean(early) + .01) / (np.mean(rest) + .01))) if early and rest else None, **measure(v, j)}


# ---------- 통계 ----------
def rank(x):
    """동점은 평균 순위"""
    _, inv, n = np.unique(x, return_inverse=True, return_counts=True)
    return (np.cumsum(n) - (n - 1) / 2)[inv]


def partial(x, y, cov, grp=None, nperm=4000, seed=0):
    """공변량(과 채널)을 뺀 뒤 x(순위)와 y 의 상관, 순열 p 값. grp 가 있으면 y 잔차를 채널 안에서만 섞는다."""
    grp = np.zeros(len(y), int) if grp is None else np.unique(grp, return_inverse=True)[1]
    Z = np.column_stack([np.eye(grp.max() + 1)[grp], *cov])
    Q = np.linalg.qr(Z)[0]
    res = lambda a: a - Q @ (Q.T @ a)
    xr, yr = res(rank(x)), res(y)
    if xr.std() < 1e-9:
        return None
    corr = lambda Y: (xr @ Y) / (np.linalg.norm(xr) * np.linalg.norm(Y, axis=0))
    r = float(corr(yr))
    rng = np.random.default_rng(seed)
    order = np.lexsort((rng.random((nperm, len(y))), np.broadcast_to(grp, (nperm, len(y)))), axis=1)
    slot = np.argsort(grp, kind="stable")
    Y = np.empty((len(y), nperm)); Y[slot] = yr[order].T
    p = (1 + np.sum(np.abs(corr(res(Y))) >= abs(r) - 1e-12)) / (nperm + 1)
    return {"r": r, "p": float(p), "n": len(y), "xr": xr, "yr": yr, "grp": grp}


def boot(s, n=1000):
    """채널째 다시 뽑은 95% 구간, 채널을 무작위 반으로 나눴을 때 두 반쪽 방향이 같은 비율(우연이면 약 50%)"""
    rng = np.random.default_rng(1); k = s["grp"].max() + 1
    xy, xx, yy = (np.bincount(s["grp"], a, k) for a in (s["xr"] * s["yr"], s["xr"] ** 2, s["yr"] ** 2))
    w = rng.multinomial(k, [1 / k] * k, n)
    r = (w @ xy) / np.sqrt((w @ xx) * (w @ yy) + 1e-12)
    half = rng.random((n, k)) < .5
    return np.percentile(r, [2.5, 97.5]), float(np.mean((half @ xy) * (~half @ xy) > 0))


def bh(ps):
    """Benjamini-Hochberg 보정 q 값"""
    ps = np.array(ps); o = np.argsort(ps); m = len(ps)
    q = np.minimum.accumulate((ps[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    out = np.empty(m); out[o] = np.minimum(q, 1); return out


def col(rows, k):
    return np.array([r[k] for r in rows], float)


def covs(rows, *ks):
    return [np.log10(col(rows, k) + 1) for k in ks]


def within(rows, k, min_n=3):
    rows = [r for r in rows if r.get(k) is not None]
    n = {}; [n.__setitem__(r["ch"], n.get(r["ch"], 0) + 1) for r in rows]
    rows = [r for r in rows if n[r["ch"]] >= min_n]
    if len(rows) < 20:
        return None
    s = partial(col(rows, k), np.log10(col(rows, "views") + 1), covs(rows, "age", "dur"), np.array([r["ch"] for r in rows]))
    if s:
        hi = s["yr"] > 0; x = col(rows, k); agg = np.mean if set(x) <= {0, 1} else np.median
        s |= {"hi": float(agg(x[hi])), "lo": float(agg(x[~hi])), "nch": int(s["grp"].max() + 1), "mult": 10 ** (s["r"] * s["yr"].std())}
    return s


def between(rows, k):
    rows = [r for r in rows if r.get(k) is not None and r["subs"]]
    ch = sorted({r["ch"] for r in rows}); ix = np.array([ch.index(r["ch"]) for r in rows]); n = np.bincount(ix)
    m = lambda a: np.bincount(ix, a) / n
    s = partial(m(rank(col(rows, k))), m(np.log10(col(rows, "views") + 1)), [m(c) for c in covs(rows, "subs", "age", "dur")])
    if s:
        o = np.argsort(s["yr"]); t = len(o) // 3; x = m(col(rows, k))
        s |= {"grp": np.arange(len(o)), "top": float(np.median(x[o[-t:]])), "bot": float(np.median(x[o[:t]]))}
    return s


def table(rows, keys):
    W, B = {k: within(rows, k) for k in keys}, {k: between(rows, k) for k in keys}
    keys = [k for k in keys if W[k] and B[k]]
    qw, qb = bh([W[k]["p"] for k in keys]), bh([B[k]["p"] for k in keys])
    print("| 지표 | 채널 안 n(채널) | 잘된 쪽 / 덜된 쪽 | r [95%] | 1SD당 조회수 배 | p | q | 반 나눔 일치 | 채널 사이 r (n) | p | q |\n|" + "---|" * 11)
    for i in sorted(range(len(keys)), key=lambda i: W[keys[i]]["p"]):
        w, b = W[keys[i]], B[keys[i]]; ci, same = boot(w)
        print(f"| {keys[i]} | {w['n']}({w['nch']}) | {w['hi']:.2f} / {w['lo']:.2f} | {w['r']:+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}] | ×{w['mult']:.2f} | {w['p']:.3f} | {qw[i]:.2f} | {same:.0%} | {b['r']:+.2f} ({b['n']}) | {b['p']:.3f} | {qb[i]:.2f} |")


def test():
    rng = np.random.default_rng(3); g = np.repeat(np.arange(40), 5); base = rng.normal(0, 2, 40)[g]
    x, noise, age = rng.normal(size=200), rng.normal(size=200), rng.normal(size=200)
    y = base + .5 * x + age + rng.normal(size=200)
    hit = partial(x, y, [age], g)
    assert hit["p"] < .001 and .3 < hit["r"] < .6, hit["r"]
    ps = [partial(rng.normal(size=200) + base, y, [age], g, 400, s)["p"] for s in range(100)]  # 채널 차이만 있는 가짜 지표
    assert np.mean(np.array(ps) < .05) <= .12, "채널 효과가 새어 든다"
    assert np.allclose(bh([.01, .04, .03, .5]), [.04, .16 / 3, .16 / 3, .5])
    assert list(rank(np.array([3, 1, 1]))) == [3, 1.5, 1.5]
    for s in ("월 5,900만 원을", "3천만원 버는", "1억을 벌", "매달 500만원", "천만 원", "몇 억", "300달러", "1,800만 원"):
        assert MONEY.search(s), s
    for s in ("조회수 100만 회", "60대 70대", "하나도 원래", "2026년 5월", "수원 사는"):
        assert not MONEY.search(s), s
    print("자기검사 통과")


def claims(rows):
    """2026-12-09 hook_structure.md / cut_rhythm.md 주장 재확인. 컷 위치는 같은 컷을 임의로 민 기준선과 비교."""
    med = lambda k: np.round(np.percentile([r[k] for r in rows if r.get(k) is not None], [25, 50, 75]), 2)
    print("\n## 앞선 주장 재확인 (전체 n=%d)" % len(rows))
    fw = col([r for r in rows if r["_첫단어"] is not None], "_첫단어")
    print(f"첫 단어 0.0s: {np.mean(fw == 0):.0%}, 0.5s 초과 {np.mean(fw > .5):.0%}, 1s 초과 {np.mean(fw > 1):.0%}; 영상 맨 앞 무음 0.3s 이상 {np.mean(col(rows, '_처음무음ms') >= 300):.1%}")
    for k in ("변화/10s 0-10s", "변화/10s 0-30s", "변화/10s 30-120s", "큰 변화/10s 0-30s", "큰 변화/10s 30-120s", "첫 금액(s)", "첫 숫자(s)", "첫 질문(s)", "G 첫 자료화면(s, 60 상한)", "얼굴 칸 비율 0-30s", "얼굴 칸 비율 30-120s"):
        print(f"{k}: p25/50/75 = {med(k)}")
    gx = [r["G 첫 자료화면(s, 60 상한)"] for r in rows if "G 첫 자료화면(s, 60 상한)" in r]
    print(f"첫 자료화면 10s 안 {np.mean(np.array(gx) < 10):.0%}, 20s 뒤 {np.mean(np.array(gx) > 20):.0%} (n={len(gx)})")
    rng = np.random.default_rng(0); P = []
    for r in rows:
        d = WORK / r["id"]
        ws = [w for s in jload(d / "words.json")["segments"] for w in s["words"]]
        cuts = np.array([c["t"] for c in jload(d / "frames.json")["cuts"]])
        if len(ws) < 50 or len(cuts) < 10:
            continue
        t0, t1 = np.array([w["t0"] for w in ws]), np.maximum.accumulate([w["t1"] for w in ws]); end = t1[-1]
        def pos(ts):
            i = np.clip(np.searchsorted(t1, ts), 1, len(t1) - 1); a, b = ts - t1[i - 1], ts - t1[i]
            return np.mean((t0[i] < ts) & (ts < t1[i])), np.where(np.abs(a) < np.abs(b), a, b) * 1000
        in_, off = pos(cuts); sh = [pos((cuts + s) % end) for s in rng.uniform(5, end - 5, 20)]
        g = t0[1:] - t1[:-1]; g = g[g > .02] * 1000
        P.append([in_, np.mean([s[0] for s in sh]), np.median(off), np.median(np.concatenate([s[1] for s in sh])),
                  np.mean(np.abs(off) <= 100), np.mean([np.mean(np.abs(s[1]) <= 100) for s in sh]),
                  *np.percentile(off, [10, 90]), *np.percentile(np.concatenate([s[1] for s in sh]), [10, 90]), *np.percentile(g, [50, 75, 90, 95]), r["dur"] / len(cuts)])
    P = np.array(P)
    for i, name in enumerate(["단어 안 컷 비율", "└ 임의 위치 기준선", "컷−단어끝 중앙 ms", "└ 기준선", "단어끝 ±100ms 안 컷", "└ 기준선", "컷−단어끝 p10", "컷−단어끝 p90", "└ 기준선 p10", "└ 기준선 p90", "쉼 p50 ms", "쉼 p75", "쉼 p90", "쉼 p95", "변화 간격 평균 s"]):
        print(f"{name}: 영상별 중앙 {np.median(P[:, i]):.3g} (p25~p75 {np.percentile(P[:, i], 25):.3g}~{np.percentile(P[:, i], 75):.3g}) n={len(P)}")
    for a, b, n in ((0, 1, "단어 안"), (2, 3, "중앙 오프셋"), (4, 5, "단어끝 ±100ms")):
        dlt = P[:, a] - P[:, b]; print(f"실제−기준선 {n}: {np.median(dlt):+.3g}, 실제가 더 큰 영상 {np.mean(dlt > 0):.0%}")


def main():
    OUT.mkdir(parents=True, exist_ok=True); cache = OUT / "rows.json"
    rows = jload(cache) if "--cached" in sys.argv else load()
    for r in rows:  # Gemini 파일은 나중에 고쳐질 수 있어 늘 새로 읽는다
        for k in [k for k in r if k.startswith("G ")]:
            del r[k]
        r |= gemini(r["id"])
    cache.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    keys = list(dict.fromkeys(k for r in rows for k in r)); keys = [k for k in keys if k not in ("id", "ch", "channel", "views", "subs", "age", "dur", "replay")]
    with open(OUT / "rows.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)
    keys = [k for k in keys if not k.startswith("_")]
    main_ = [r for r in rows if r["age"] >= MIN_AGE]
    print(f"측정 {len(rows)}편, 업로드 {MIN_AGE}일 이상 {len(main_)}편, 채널 {len({r['ch'] for r in main_})}개, 지표 {len(keys)}개\n\n## 주 분석")
    table(main_, keys)
    print("\n## 조건을 바꿔도 남는가 (채널 안 r)\n| 지표 | 주 분석 | 업로드 30일 이상 | 8분 이상 | 구독자 3만 미만 | 3만 이상 | 채널 4편 이상 |\n|" + "---|" * 7)
    subsets = [(main_, 3), ([r for r in main_ if r["age"] >= 30], 3), ([r for r in main_ if r["dur"] >= 480], 3), ([r for r in main_ if r["subs"] and r["subs"] < 3e4], 3), ([r for r in main_ if r["subs"] and r["subs"] >= 3e4], 3), (main_, 4)]
    for k in keys:
        s = [within(a, k, n) for a, n in subsets]
        print(f"| {k} | " + " | ".join(f"{x['r']:+.2f} ({x['n']})" if x else "-" for x in s) + " |")
    print("\n## 채널 사이 차이가 주제 탓인가 (r, n, p, 반 나눔 일치, 상위⅓/하위⅓ 채널 중앙)\n| 지표 | 전체 | 제목에 돈·부업 낱말 있는 영상만 | 없는 영상만 |\n|---|---|---|---|")
    topic = lambda r: bool(re.search("부업|수익|월급|벌|버는|매출|만 ?원|억|돈", jload(REFS / f"{r['id']}.info.json")["title"]))
    on = {r["id"]: topic(r) for r in main_}
    for k in ("금액 횟수 0-30s", "첫 금액(s)", "첫 숫자(s)", "큰 변화/10s 0-30s", "큰 변화/10s 30-120s", "질문 횟수 0-30s"):
        print(f"| {k} | " + " | ".join("{r:+.2f} ({n}) {p:.3f}, {h:.0%}, {top:.1f}/{bot:.1f}".format(h=boot(b)[1], **b) for b in (between(a, k) for a in (main_, [r for r in main_ if on[r["id"]]], [r for r in main_ if not on[r["id"]]]))) + " |")
    hm = [r for r in rows if r["replay"] is not None]
    print(f"\n## 보조: 유튜브 '많이 다시 본 구간' 10~120초 평균 / 그 뒤 평균 (n={len(hm)})\n| 지표 | r (n) | p | q |\n|---|---|---|---|")
    S = []
    for k in keys:
        a = [r for r in hm if r.get(k) is not None]
        s = partial(col(a, k), col(a, "replay"), covs(a, "dur", "views", "age"))
        if s: S.append((k, s))
    for (k, s), q in sorted(zip(S, bh([s["p"] for _, s in S])), key=lambda z: z[0][1]["p"]):
        print(f"| {k} | {s['r']:+.2f} ({s['n']}) | {s['p']:.3f} | {q:.2f} |")
    claims(rows)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test() if "--test" in sys.argv else main()
