"""Description audit, within channel. python desc_audit.py <prefix> -> stdout markdown
Uses every description collected (data/desc/*.jsonl). Each cue: channels where videos with the cue beat the same channel's others."""
import collections, csv, glob, json, re, sys, statistics as st
from scipy.stats import binomtest
prefix = sys.argv[1]
rows = {r["video_id"]: r for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig")) if r["perf"] not in ("", "0")}
desc = {}
for f in glob.glob("data/desc/*.jsonl"):
    for l in open(f, encoding="utf-8"):
        d = json.loads(l)
        if d.get("description") is not None: desc[d["video_id"]] = d["description"]
V = [v for v in rows if v in desc]
LINK = r"https?://|www\.|\.com|\.kr|bit\.ly"
head = lambda t: t[:150]  # shown above the "더보기" fold
first = lambda t: t.strip().split("\n")[0] if t.strip() else ""
CUES = {
    "설명란 비어 있음": lambda t: len(t.strip()) == 0,
    "첫 150자 안에 링크": lambda t: re.search(LINK, head(t)) is not None,
    "첫 줄이 링크/신청 안내": lambda t: re.search(LINK + r"|신청|받기|다운|무료", first(t)) is not None,
    "링크 없음": lambda t: re.search(LINK, t) is None,
    "링크 5개 이상": lambda t: len(re.findall(LINK, t)) >= 5,
    "타임스탬프(챕터)": lambda t: len(re.findall(r"\b\d{1,2}:\d{2}\b", t)) >= 3,
    "해시태그 있음": lambda t: "#" in t,
    "해시태그 5개 이상": lambda t: t.count("#") >= 5,
    "'무료' 언급": lambda t: "무료" in t,
    "첫 150자에 '무료'": lambda t: "무료" in head(t),
    "신청·받기·다운로드 안내": lambda t: re.search(r"신청|받기|받으세요|다운로드|다운받|자료 ?받", t) is not None,
    "카카오 오픈채팅": lambda t: "open.kakao" in t or "오픈채팅" in t or "오픈톡" in t,
    "카톡 채널(pf.kakao)": lambda t: "pf.kakao" in t,
    "구글폼·신청서": lambda t: re.search(r"forms\.gle|docs\.google\.com/forms|naver\.me|form\.naver|tally\.so|typeform", t) is not None,
    "인스타그램": lambda t: "instagram" in t.lower() or "인스타" in t,
    "블로그·카페": lambda t: re.search(r"blog\.naver|cafe\.naver|tistory|블로그|카페", t) is not None,
    "스마트스토어·쇼핑 링크": lambda t: re.search(r"smartstore|coupang|쿠팡|구매|상품", t) is not None,
    "강의·클래스 판매 링크": lambda t: re.search(r"class101|클래스|강의|수강|코칭|컨설팅", t) is not None,
    "책 홍보": lambda t: re.search(r"교보|yes24|알라딘|도서|책 ", t) is not None,
    "비즈니스 이메일": lambda t: re.search(r"[\w.]+@[\w.]+", t) is not None,
    "출연·제보 모집": lambda t: re.search(r"출연|제보|섭외|인터뷰 신청", t) is not None,
    "구독·좋아요 요청": lambda t: re.search(r"구독|좋아요|알림 ?설정", t) is not None,
    "댓글 유도": lambda t: re.search(r"댓글", t) is not None,
    "광고·협찬 표기": lambda t: re.search(r"유료 ?광고|협찬|광고 포함|제작 지원|#광고", t) is not None,
    "면책·투자 주의 문구": lambda t: re.search(r"투자 ?권유|책임지지|면책|참고용", t) is not None,
    "이모지 5개 이상": lambda t: len(re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", t)) >= 5,
    "▶·✅·📌 같은 글머리 기호": lambda t: re.search(r"[▶►✅📌✔︎■●◆★☞👉]", t) is not None,
    "첫 줄이 영상 요약 문장": lambda t: len(first(t)) >= 20 and re.search(LINK, first(t)) is None and "#" not in first(t),
    "출연자 소개(대표·사장·님)": lambda t: re.search(r"대표|사장|님 소개|출연자|게스트", t) is not None,
    "수익·매출 숫자": lambda t: re.search(r"\d[\d,.]*\s*(만\s*원|억|천만|만원)|매출|월\s*\d+", t) is not None,
}
L = lambda t: len(t.strip())
BINS = [(1, 100), (100, 300), (300, 600), (600, 1000), (1000, 2000), (2000, 99999)]
def audit(name, f):
    g = [v for v in V if f(desc[v])]
    if len(g) < 30: return
    bych = collections.defaultdict(lambda: ([], []))
    for v in V: bych[rows[v]["channel_id"]][0 if f(desc[v]) else 1].append(float(rows[v]["perf"]))
    win = tot = 0
    for a, b in bych.values():
        if len(a) >= 2 and len(b) >= 2 and st.median(a) != st.median(b): tot += 1; win += st.median(a) > st.median(b)
    if tot < 10: return
    p = binomtest(win, tot).pvalue
    s = "★" if p < .01 else "☆" if p < .05 else ""
    print(f"| {name} | {len(g)} ({len(g) / len(V):.0%}) | {win}/{tot} | {win / tot:.0%} | {p:.2g} {s} |")
print(f"## 설명란 검증: {prefix} (설명란 {len(V)}개, 채널 {len({rows[v]['channel_id'] for v in V})}개)\n")
print("| 요소 | n (비율) | 이긴 채널/비교 | 승률 | p |\n|---|---|---|---|---|")
for n, f in CUES.items(): audit(n, f)
print("\n### 설명란 길이 (글자 수)\n\n| 구간 | n (비율) | 이긴 채널/비교 | 승률 | p |\n|---|---|---|---|---|")
for lo, hi in BINS: audit(f"{lo}~{hi - 1}자", lambda t, lo=lo, hi=hi: lo <= L(t) < hi)
