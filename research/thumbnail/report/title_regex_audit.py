"""Tag-free title audit on every title of a dataset. python title_regex_audit.py <prefix> -> stdout markdown
Regex cues + title length bins, each checked within channel (cue titles' median perf vs same channel's other titles, sign test)."""
import csv, collections, re, sys, statistics as st
from scipy.stats import binomtest
prefix = sys.argv[1]
rows = [r for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig")) if r["perf"] not in ("", "0")]
L = lambda t: len(re.sub(r"\s", "", t))
CUES = {
    "숫자 있음": r"\d", "금액(만원·억·원)": r"\d[\d,.]*\s*(만\s*원|억|천만|만원|원)", "나이(N살·N대)": r"\d+\s*(살|세|대\b|대 )",
    "기간(N일·주·개월·년)": r"\d+\s*(일|주|개월|달|년|시간|분)\s*(만|동안|안에|뒤|후)?", "'만에'": r"만에",
    "퍼센트": r"\d+\s*%", "배수(N배)": r"\d+\s*배", "개수(N가지·개·선)": r"\d+\s*(가지|개|선|종|단계|곳)",
    "물음표": r"\?", "느낌표": r"!", "말줄임(...)": r"\.\.\.|…", "따옴표 대사": r"[\"“”'‘’]",
    "대괄호 [ ]": r"\[|\]", "괄호 ( )": r"\(|\)", "세로바 |": r"\|", "이모지": r"[\U0001F300-\U0001FAFF☀-➿]",
    "무료": r"무료|공짜|free|FREE", "공개": r"공개", "비밀·몰래": r"비밀|몰래|아무도|숨겨|아무나", "총정리·몰아보기": r"총정리|몰아보기|통합본|모음|한방에",
    "방법·법": r"방법|하는 법|하는법", "이유": r"이유", "진짜·실제": r"진짜|실제|리얼|실화", "절대·무조건": r"절대|무조건|반드시|꼭",
    "하지 마세요·마라": r"마세요|마라|말라|하지 ?마", "망함·실패": r"망|실패|후회|손해|폭망", "부자·돈": r"부자|돈|수익|월급|연봉",
    "왕초보·누구나": r"초보|왕초보|누구나|처음|입문", "AI·GPT": r"AI|GPT|챗GPT|클로드|Claude|제미나이|Gemini|ai",
    "2인칭(당신·여러분)": r"당신|여러분|너희|니가|네가", "1인칭(저·제가·나)": r"제가|저는|내가|나는|저의|우리", "영어 단어 3자+": r"[A-Za-z]{3,}",
    "회차(N강·N편·EP)": r"\d+\s*(강|편|화|탄|부)\b|EP\.?\s*\d|ep\.?\s*\d", "#해시태그": r"#",
}
BINS = [(0, 15), (15, 20), (20, 25), (25, 30), (30, 35), (35, 40), (40, 50), (50, 999)]
def audit(name, f):
    g = [r for r in rows if f(r)]
    if len(g) < 30: return
    bych = collections.defaultdict(lambda: ([], []))
    for r in rows: bych[r["channel_id"]][0 if f(r) else 1].append(float(r["perf"]))
    win = tot = 0
    for a, b in bych.values():
        if len(a) >= 2 and len(b) >= 2 and st.median(a) != st.median(b): tot += 1; win += st.median(a) > st.median(b)
    if tot < 10: return
    p = binomtest(win, tot).pvalue
    s = "★" if p < .01 else "☆" if p < .05 else ""
    pool = st.median(float(r["perf"]) for r in g) / st.median(float(r["perf"]) for r in rows if not f(r))
    print(f"| {name} | {len(g)} | {pool:.2f}x | {win}/{tot} | {win / tot:.0%} | {p:.2g} {s} |")
print(f"## 제목 정규식 검증: {prefix} (제목 {len(rows)}개, 채널 {len({r['channel_id'] for r in rows})}개, 태그 없이 전체)\n")
print("채널 안 비교: 채널마다 요소 있는 제목(2개 이상) vs 없는 제목(2개 이상)의 중앙 perf. 이긴 채널 비율 50%면 효과 없음.\n")
print("| 요소 | n | 전체 배수 | 이긴 채널/비교 | 승률 | p |\n|---|---|---|---|---|---|")
for n, rx in CUES.items(): audit(n, lambda r, rx=re.compile(rx): rx.search(r["title"]) is not None)
print("\n### 제목 길이 (공백 제외 글자 수)\n\n| 구간 | n | 전체 배수 | 이긴 채널/비교 | 승률 | p |\n|---|---|---|---|---|---|")
for lo, hi in BINS: audit(f"{lo}~{hi - 1}자", lambda r, lo=lo, hi=hi: lo <= L(r["title"]) < hi)
print("\n### 숫자 위치\n\n| 구간 | n | 전체 배수 | 이긴 채널/비교 | 승률 | p |\n|---|---|---|---|---|---|")
def first_digit(t):
    m = re.search(r"\d", t); return m.start() / max(len(t), 1) if m else None
audit("첫 숫자가 앞 1/3", lambda r: (first_digit(r["title"]) is not None) and first_digit(r["title"]) < 1 / 3)
audit("첫 숫자가 뒤 1/3", lambda r: (first_digit(r["title"]) is not None) and first_digit(r["title"]) >= 2 / 3)
audit("숫자 2개 이상", lambda r: len(re.findall(r"\d+", r["title"])) >= 2)
