"""Title feature analysis. perf = views / channel median views (shorts excluded).
Writes data/videos_feat.csv and data/title_report.md"""
import csv, re, sys, statistics as st
from collections import Counter, defaultdict
from scipy.stats import mannwhitneyu

prefix = sys.argv[1]
# long-form only; skip the 3 newest uploads per channel (views still climbing)
rows = [r for r in csv.DictReader(open(f"data/{prefix}_videos.csv", encoding="utf-8-sig"))
        if int(float(r["duration"] or 0)) > 70 and int(r.get("idx", 99)) >= 3]
by_ch = defaultdict(list)
for r in rows:
    r["views"] = int(r["views"]); by_ch[r["channel_id"]].append(r)
for vs in by_ch.values():
    med = st.median(v["views"] for v in vs) or 1
    for v in vs:
        v["perf"] = v["views"] / med

EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
FEATS = {
    "숫자 포함": lambda t: bool(re.search(r"\d", t)),
    "물음표(?)": lambda t: "?" in t,
    "느낌표(!)": lambda t: "!" in t,
    "말줄임(...)": lambda t: "..." in t or "…" in t,
    "대괄호 [ ]": lambda t: "[" in t,
    "소괄호 ( )": lambda t: "(" in t,
    "따옴표 인용": lambda t: bool(re.search(r"['\"‘’“”]", t)),
    "이모지": lambda t: bool(EMOJI.search(t)),
    "해시태그 #": lambda t: "#" in t,
    "구분자 | ": lambda t: "|" in t,
    "영어 섞임": lambda t: bool(re.search(r"[A-Za-z]{3,}", t)),
    "ㅋㅋ/ㅠㅠ": lambda t: bool(re.search(r"[ㅋㅎㅠㅜ]{2,}", t)),
    "최상급(역대급/최고/최초/레전드)": lambda t: bool(re.search(r"역대급|최고|최초|레전드|최악|처음|미친", t)),
    "금액·돈": lambda t: bool(re.search(r"\d+\s*(만원|억|원|천만)|돈|부자", t)),
    "부정·위기(망|충격|경고|사라)": lambda t: bool(re.search(r"망했|충격|경고|위기|사라|몰락|폭망|논란", t)),
    "2인칭·청자(당신|여러분|너)": lambda t: bool(re.search(r"당신|여러분|너희|너는|님들", t)),
    "질문형 어미(까|나요|일까)": lambda t: bool(re.search(r"(까|나요|는지|일까)\??$", t.strip())),
    "숨김·비밀(진짜 이유|비밀|몰랐던)": lambda t: bool(re.search(r"이유|비밀|몰랐|진실|정체|숨겨", t)),
}

def length_bucket(t):
    n = len(t); return "≤15자" if n <= 15 else "16-25자" if n <= 25 else "26-40자" if n <= 40 else "41자+"

out = [f"# 제목 분석: {prefix}", "",
       f"채널 {len(by_ch)}개, 영상 {len(rows)}개. 성과지표 = 조회수 ÷ 해당 채널 중앙값 (1.0 = 채널 평균).", "",
       "## 특징별 성과 (사용률, 중앙 성과배수, 상위20%에서의 비율 vs 하위20%)", "",
       "| 특징 | 사용률 | 있을 때 성과 | 없을 때 성과 | 배수 | p값 | 상위20% 사용률 | 하위20% 사용률 |", "|---|---|---|---|---|---|---|---|"]
perfs = sorted(r["perf"] for r in rows)
hi, lo = perfs[int(len(perfs) * .8)], perfs[int(len(perfs) * .2)]
top = [r for r in rows if r["perf"] >= hi]; bot = [r for r in rows if r["perf"] <= lo]
pct = lambda xs, f: 100 * sum(f(x["title"]) for x in xs) / max(len(xs), 1)
feat_rows = []
for name, f in FEATS.items():
    yes = [r["perf"] for r in rows if f(r["title"])]; no = [r["perf"] for r in rows if not f(r["title"])]
    if len(yes) < 20: continue
    p = mannwhitneyu(yes, no).pvalue
    feat_rows.append((st.median(yes) / st.median(no), name, len(yes) / len(rows) * 100, st.median(yes), st.median(no), p, pct(top, f), pct(bot, f)))
for lift, name, use, y, n, p, t, b in sorted(feat_rows, reverse=True):
    out.append(f"| {name} | {use:.0f}% | {y:.2f} | {n:.2f} | {lift:.2f}x | {p:.3g}{' ★' if p < .01 else ''} | {t:.0f}% | {b:.0f}% |")

out += ["", "## 제목 길이", "", "| 길이 | 영상 수 | 중앙 성과 |", "|---|---|---|"]
lb = defaultdict(list)
for r in rows: lb[length_bucket(r["title"])].append(r["perf"])
for k in ["≤15자", "16-25자", "26-40자", "41자+"]:
    if lb[k]: out.append(f"| {k} | {len(lb[k])} | {st.median(lb[k]):.2f} |")

def words(t): return [w for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", t)]
tc, bc = Counter(), Counter()
for r in top: tc.update(set(words(r["title"])))
for r in bot: bc.update(set(words(r["title"])))
out += ["", "## 상위20%에서 과대표되는 단어 (최소 8회)", ""]
lifted = sorted(((tc[w] + 1) / (bc[w] + 1), w) for w in tc if tc[w] >= 8)[::-1][:40]
out.append(", ".join(f"{w}({tc[w]}/{bc[w]})" for _, w in lifted))
out += ["", "## 하위20%에서 과대표되는 단어", ""]
low = sorted(((bc[w] + 1) / (tc[w] + 1), w) for w in bc if bc[w] >= 8)[::-1][:30]
out.append(", ".join(f"{w}({bc[w]}/{tc[w]})" for _, w in low))

out += ["", "## 성과배수 TOP 60 제목", ""]
for r in sorted(rows, key=lambda r: -r["perf"])[:60]:
    out.append(f"- {r['perf']:.1f}x · {r['channel']} · {r['title']} ({r['views']:,})")

open(f"data/{prefix}_title_report.md", "w", encoding="utf-8").write("\n".join(out))
with open(f"data/{prefix}_feat.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("\n".join(out[:60]))
