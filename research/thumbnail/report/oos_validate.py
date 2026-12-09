"""Out-of-sample check: do cues picked on some channels predict which thumbnails/titles win inside channels never seen?
python oos_validate.py <prefix> -> stdout markdown. 5 folds split by channel. In the training channels each cue is kept if
the within-channel sign test gives p<0.1 (weight +1 or -1 by direction); the score is the sum of kept weights.
In the held-out channels: Spearman(score, perf) per channel, then sign test over channels, plus top vs bottom score tier."""
import csv, glob, hashlib, statistics as st, sys, zlib
from scipy.stats import binomtest, spearmanr
prefix = sys.argv[1]
src = open("channel_audit.py", encoding="utf-8").read()
exec(src[src.index("import csv"):src.index('print("| 요소')])  # vis, tit, perf, man, ch, TH-based CUES
TC = {}
tsrc = open("title_audit.py", encoding="utf-8").read()
exec(tsrc[tsrc.index("h = lambda"):tsrc.index("RX = ")].replace("CUES", "TC"))
num = lambda x: float(x) if x not in ("", None) else None
typo = {}
for f in glob.glob(f"data/typo/{prefix}_*.csv"):
    for r in csv.DictReader(open(f, encoding="utf-8")): typo[r["video_id"]] = r
def px(k, lo, hi):
    return lambda v: v in typo and num(typo[v].get(k)) is not None and lo <= num(typo[v][k]) < hi
PX = {"픽셀 헤드라인 18~25%": px("head_h_pct", 18, 25), "픽셀 헤드라인 15% 미만": px("head_h_pct", 0, 15),
      "픽셀 글자 면적 30~40%": px("text_area_pct", 30, 40), "픽셀 글자 면적 22% 미만": px("text_area_pct", 0.01, 22),
      "픽셀 자간 0.86 이상": px("advance", 0.86, 99), "픽셀 크기비 7배 이상": px("size_ratio", 7, 1e9),
      "픽셀 하단 73~84%": px("head_cy", 0.73, 0.84)}

def run(label, V, feats):
    """V: video ids; feats: name -> predicate on video id."""
    fold = {v: zlib.crc32(ch[v].encode()) % 5 for v in V}
    rhos, kept_all, ratios = [], [], []
    for k in range(5):
        tr = [v for v in V if fold[v] != k]; te = [v for v in V if fold[v] == k]
        bych = {}
        for v in tr: bych.setdefault(ch[v], []).append(v)
        W = {}
        for name, f in feats.items():
            win = tot = 0
            for vs in bych.values():
                a = [perf[v] for v in vs if f(v)]; b = [perf[v] for v in vs if not f(v)]
                if a and b and st.median(a) != st.median(b): tot += 1; win += st.median(a) > st.median(b)
            if tot >= 8 and binomtest(win, tot).pvalue < 0.1: W[name] = 1 if win * 2 > tot else -1
        kept_all.append(W)
        score = {v: sum(w for n, w in W.items() if feats[n](v)) for v in te}
        tch = {}
        for v in te: tch.setdefault(ch[v], []).append(v)
        for vs in tch.values():
            if len(vs) < 6 or len({score[v] for v in vs}) < 2: continue
            rhos.append(spearmanr([score[v] for v in vs], [perf[v] for v in vs])[0])
            m = st.median(score[v] for v in vs)  # strict split: ties at the median go to neither side
            a = [perf[v] for v in vs if score[v] > m]; b = [perf[v] for v in vs if score[v] < m]
            if a and b and st.median(b) > 0: ratios.append(st.median(a) / st.median(b))
    pos = sum(r > 0 for r in rhos); nz = sum(r != 0 for r in rhos)
    p = binomtest(pos, nz).pvalue if nz else 1
    star = "★" if p < .01 else "☆" if p < .05 else ""
    stable = sorted({n for W in kept_all for n in W if sum(n in X for X in kept_all) == 5},
                    key=lambda n: -kept_all[0].get(n, 0))
    print(f"| {label} | {len(V)} | {len(rhos)} | {st.median(rhos):+.3f} | {pos}/{nz} ({pos / max(nz, 1):.0%}) | {p:.2g} {star} "
          f"| {st.median(ratios):.2f}x | {', '.join(('+' if kept_all[0][n] > 0 else '−') + n for n in stable)} |")

ids = [v for v in man if v in vis and v in perf]
seen, VT = set(), []
for v in ids:
    h5 = hashlib.md5(open(man[v], "rb").read()).hexdigest()
    if h5 not in seen: seen.add(h5); VT.append(v)
print(f"## 채널 분할 검증: {prefix}\n\n| 점수 | 영상 | 시험 채널 | 채널 내 ρ 중앙 | ρ>0 채널 | 부호검정 p | 채널별 점수 위/아래 perf 배수(중앙) | 5개 접기 모두에서 뽑힌 요소 |\n|---|---|---|---|---|---|---|---|")
run("썸네일 눈 태그", VT, {n: (lambda f: lambda v: f(vis[v]))(f) for n, f in CUES.items()})
VP = [v for v in VT if v in typo]
run("썸네일 픽셀", VP, PX)
run("썸네일 눈+픽셀", VP, {**{n: (lambda f: lambda v: f(vis[v]))(f) for n, f in CUES.items()}, **PX})
VTT = [v for v in tit if v in perf and v in ch]
run("제목", VTT, {n: (lambda f: lambda v: f(tit[v]))(f) for n, f in TC.items()})
VB = [v for v in VT if v in tit]
run("썸네일+제목", VB, {**{n: (lambda f: lambda v: f(vis[v]))(f) for n, f in CUES.items()},
                      **{"제목 " + n: (lambda f: lambda v: f(tit[v]))(f) for n, f in TC.items()}})
