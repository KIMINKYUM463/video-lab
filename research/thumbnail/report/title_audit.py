"""Within-channel check of title cues. python title_audit.py <prefix> -> stdout markdown table
For each cue: channels where the cue's titles beat the same channel's other titles (median perf), sign test."""
import csv, collections, glob, json, re, sys, statistics as st
from scipy.stats import binomtest
prefix = sys.argv[1]
rows = list(csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig")))
perf = {r["video_id"]: float(r["perf"]) for r in rows}
ch = {r["video_id"]: r["channel_id"] for r in rows}
title = {r["video_id"]: r["title"] for r in rows}
tit = {}
for f in glob.glob("data/tags/*_title_*.jsonl"):
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l); tit[d["video_id"]] = d
        except Exception: pass
V = [v for v in tit if v in perf]
h = lambda k: (lambda d: k in (d.get("hook_type") or []))
CUES = {"결과 증명": h("result_proof"), "how_to": h("how_to"), "비밀·내부자": h("insider_secret"), "숫자 리스트": h("number_list"),
        "대사 인용": h("quote_dialogue"), "경고·공포": h("warning_fear"), "고백·폭로": h("confession"), "도전·실험": h("challenge_experiment"),
        "시리즈 회차": h("series_episode"), "대상 호명": h("identity_callout"), "극단·충격": h("shock_extreme"),
        "부정어": lambda d: d.get("negation") is True, "반전": lambda d: d.get("contrast_twist") is True,
        "2인칭": lambda d: d.get("voice") == "second_person", "구체 숫자": lambda d: d.get("has_specific_number") is True,
        "금액": lambda d: d.get("money_amount_krw") not in (None, 0), "나이": lambda d: d.get("has_age") is True,
        "기간": lambda d: d.get("has_time_period") is True, "첫 10자 훅": lambda d: d.get("front_loaded_hook") is True,
        "명확성 5": lambda d: d.get("clarity") == 5, "구체성 5": lambda d: d.get("specificity") == 5,
        "궁금증 1": lambda d: d.get("curiosity") == 1, "중립 감정": lambda d: d.get("emotion") == "neutral",
        "욕망 감정": lambda d: d.get("emotion") == "greed_desire", "무료 제공": lambda d: d.get("free_offer") is True}
RX = {"묶음어(몰아보기·총정리·통합본·벼락치기)": r"몰아보기|총정리|통합본|벼락치기|모음"}
print(f"| 요소 ({prefix}, 제목 {len(V)}개) | n | 채널 | 이긴 채널/비교 가능 | 부호검정 p |\n|---|---|---|---|---|")
items = list(CUES.items()) + [(k, (lambda rx: lambda d, v=None: False)(rx)) for k in []]
def audit(name, f):
    g = [v for v in V if f(v)]
    if len(g) < 15: return
    c = collections.Counter(ch[v] for v in g); win = tot = 0
    for k in c:
        a = [perf[v] for v in V if ch[v] == k and f(v)]; b = [perf[v] for v in V if ch[v] == k and not f(v)]
        if a and b and st.median(a) != st.median(b): tot += 1; win += st.median(a) > st.median(b)
    p = binomtest(win, tot).pvalue if tot else 1
    s = "★" if p < .01 else "☆" if p < .05 else ""
    print(f"| {name} | {len(g)} | {len(c)} | {win}/{tot} ({win / max(tot, 1):.0%}) | {p:.2g} {s} |")
for name, f in CUES.items(): audit(name, lambda v, f=f: f(tit[v]))
for name, rx in RX.items(): audit(name, lambda v, rx=rx: re.search(rx, title[v]) is not None)
