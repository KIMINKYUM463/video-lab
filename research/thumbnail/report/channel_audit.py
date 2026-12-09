"""Is a thumbnail finding spread across channels or driven by one? python channel_audit.py <prefix> -> stdout table
For each cue: n, channels, top channel share, and a channel-level sign test: in how many channels that have both
cue and non-cue thumbnails does the cue beat the channel's non-cue median."""
import csv, collections, sys, statistics as st
from scipy.stats import binomtest
sys.argv = sys.argv[:2]
exec(open("combo_analysis.py", encoding="utf-8").read().split("rows = []")[0])
ch = {r["video_id"]: r["channel_id"] for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig"))}
V = [v for v in man if v in vis and v in perf]
CUES = {**{k: v for k, v in TH.items() if k != "얼굴 있음"}, "얼굴 있음": lambda d: (d.get("n_people") or 0) > 0,
        "파랑 강조": lambda d: d.get("text_accent_color") == "blue",
        "노랑 강조": lambda d: d.get("text_accent_color") == "yellow",
        "노랑·검정": lambda d: d.get("color_scheme") == "yellow_black",
        "느낌표": lambda d: d.get("has_exclaim") is True,
        "선착순·마감": lambda d: d.get("scarcity_cue") is True,
        "일러스트 배경": lambda d: d.get("background_type") == "illustration",
        "어두운 무드": lambda d: d.get("color_scheme") == "dark_moody",
        "키즈 만화": lambda d: d.get("style") == "kids_cartoon",
        "헤비 고딕": lambda d: d.get("font_family") == "heavy_gothic",
        "글자 높이 10% 미만": lambda d: (d.get("text_height_pct") or 0) < 10 and d.get("has_text") is True,
        "가독성 1~2": lambda d: (d.get("mobile_legibility") or 5) <= 2,
        "두꺼운 외곽선": lambda d: d.get("text_outline") == "thick",
        "화살표": lambda d: d.get("has_arrow") is True,
        "모자이크·가림": lambda d: d.get("has_blur_mosaic") is True,
        "결과 증명 비주얼": lambda d: d.get("result_proof_visual") is True,
        "주는 사람 등장": lambda d: d.get("giver_present") is True,
        "얇은 외곽선": lambda d: d.get("text_outline") == "thin",
        "굵기3": lambda d: d.get("font_weight") == 3,
        "중앙 글자": lambda d: d.get("text_position") == "center",
        "무료 단어": lambda d: d.get("free_word_in_thumb") is True}
print("| 요소 | n | 채널 | 최다 채널 비중 | 이긴 채널/비교 가능 채널 | 부호검정 p |\n|---|---|---|---|---|---|")
for name, f in CUES.items():
    g = [v for v in V if f(vis[v])]
    if len(g) < 15: continue
    c = collections.Counter(ch[v] for v in g)
    win = tot = 0
    for k in c:
        a = [perf[v] for v in V if ch[v] == k and f(vis[v])]; b = [perf[v] for v in V if ch[v] == k and not f(vis[v])]
        if a and b and st.median(a) != st.median(b): tot += 1; win += st.median(a) > st.median(b)
    p = binomtest(win, tot).pvalue if tot else 1
    print(f"| {name} | {len(g)} | {len(c)} | {c.most_common(1)[0][1] / len(g):.0%} | {win}/{tot} ({win / max(tot, 1):.0%}) | {p:.2g} |")
