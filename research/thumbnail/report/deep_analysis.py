"""Deep cuts for the skill: python deep_analysis.py <prefix> [free] -> data/<prefix>_deep.md
- thumbnails: dedupe identical images (md5), median perf + hi share per tag value, combos of lead-magnet cues
- titles: if 'free', restrict to channel-given free offers and test hooks + free-word placement inside them"""
import csv, glob, hashlib, json, re, sys, statistics as st
from collections import defaultdict
from itertools import combinations
from scipy.stats import mannwhitneyu

prefix, FREE = sys.argv[1], "free" in sys.argv[2:]
perf = {r["video_id"]: float(r["perf"]) for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig"))}
titles = {r["video_id"]: r["title"] for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig"))}
man = json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8"))

def load(kind):
    out = {}
    for f in sorted(glob.glob(f"data/tags/*_{kind}_*.jsonl")):
        for l in open(f, encoding="utf-8"):
            try: d = json.loads(l); out[d["video_id"]] = d
            except Exception: pass
    return out
vis, tit = load("vision"), load("title")
L = [f"# 심층 분석: {prefix}", "", "perf = 조회수 ÷ 채널 중앙값. 중앙값 비교, ★ p<0.01 ☆ p<0.05 (Mann-Whitney, 해당 값 vs 나머지).", ""]

def star(p): return "★" if p < .01 else "☆" if p < .05 else ""
def table(title, groups, base, min_n=12):
    """groups: {label: [perf...]}, base: all perf list"""
    rows = []
    for k, v in groups.items():
        rest = list(base);
        if len(v) < min_n: continue
        others = [x for x in base]  # approximate "rest" by full base minus this group (same objects ok for MWU)
        for x in v:
            try: others.remove(x)
            except ValueError: pass
        if len(others) < min_n: continue
        p = mannwhitneyu(v, others).pvalue
        rows.append((st.median(v) / st.median(others), k, len(v), st.median(v), p))
    rows.sort(reverse=True)
    out = [f"### {title}", "", "| 값 | n | 중앙 perf | vs 나머지 | p |", "|---|---|---|---|---|"]
    out += [f"| {k} | {n} | {m:.2f} | {r:.2f}x | {p:.2g} {star(p)} |" for r, k, n, m, p in rows]
    return out + [""]

# ---------- thumbnails ----------
seen, T = set(), []
for i in man:
    if i["video_id"] not in vis or i["video_id"] not in perf: continue
    try: h = hashlib.md5(open(i["file"], "rb").read()).hexdigest()
    except Exception: continue
    if h in seen: continue  # reused card images would double-count
    seen.add(h); T.append(i["video_id"])
L += [f"## A. 썸네일 {len(T)}장 (동일 이미지 중복 제거 후)", ""]
base = [perf[i] for i in T]
CAT = ["font_family", "font_weight", "letter_spacing", "line_spacing", "text_outline", "text_shadow", "text_box",
       "text_main_color", "text_accent_color", "text_position", "text_role", "font_family_secondary", "layout",
       "background_type", "color_scheme", "style", "expression", "gaze", "face_position", "offer_object_visible"]
BOOL = ["free_word_in_thumb", "value_anchor", "how_to_get_cue", "scarcity_cue", "giver_present", "result_proof_visual",
        "reveal_framing", "has_money_in_text", "has_number_in_text", "has_question_mark", "has_exclaim", "has_arrow",
        "has_circle_highlight", "has_red_box", "has_blur_mosaic", "has_series_label", "before_after_compare",
        "person_cutout", "person_outline_glow", "mouth_open", "eyes_wide", "hand_gesture", "has_money_visual", "english_in_text"]
BUCKET = {"outline_px_ratio": [0, 1, 4, 8, 99], "text_height_pct": [0, 10, 15, 20, 30, 101], "n_chars_total": [0, 1, 8, 13, 19, 31, 999],
          "n_text_lines": [0, 1, 2, 3, 4, 99], "main_face_area_pct": [0, 1, 6, 16, 31, 101], "n_text_colors": [0, 1, 2, 3, 4, 99],
          "title_text_overlap": [0, 1, 31, 61, 101], "curiosity_gap": [1, 2, 3, 4, 5, 6], "clutter": [1, 2, 3, 4, 5, 6],
          "mobile_legibility": [1, 2, 3, 4, 5, 6], "expression_intensity": [1, 2, 3, 4, 5, 6]}
def bucket(k, v):
    e = BUCKET[k]
    for a, b in zip(e, e[1:]):
        if a <= v < b: return f"{a}" if b - a == 1 else f"{a}-{b-1}"
for k in CAT + BOOL + list(BUCKET):
    g = defaultdict(list)
    for i in T:
        v = vis[i].get(k)
        if k in BUCKET:
            if isinstance(v, (int, float)) and not isinstance(v, bool): g[bucket(k, v)].append(perf[i])
        elif isinstance(v, list):
            for x in v: g[str(x)].append(perf[i])
        else: g[str(v)].append(perf[i])
    L += table(k, g, base)
# combos of persuasion cues (2-way) for the lead-magnet question
CUES = ["free_word_in_thumb", "giver_present", "result_proof_visual", "reveal_framing", "has_money_in_text",
        "value_anchor", "offer_object_visible!=none", "person_cutout", "has_number_in_text"]
def cue(i, c):
    if c.endswith("!=none"): return vis[i].get(c[:-6]) not in (None, "none")
    return bool(vis[i].get(c))
g = {}
for a, b in combinations(CUES, 2):
    g[f"{a} + {b}"] = [perf[i] for i in T if cue(i, a) and cue(i, b)]
L += table("단서 2개 조합 (둘 다 있을 때)", g, base, min_n=15)

# ---------- titles ----------
TT = [i for i in tit if i in perf]
if FREE:
    TT = [i for i in TT if tit[i].get("free_offer") is True]
    L += [f"## B. 채널이 직접 주는 무료 제안 제목 {len(TT)}개만", ""]
else:
    L += [f"## B. 제목 {len(TT)}개", ""]
tb = [perf[i] for i in TT]
for k in ["hook_type", "emotion", "voice", "ending", "offer_type", "value_anchor", "cta_in_title", "front_loaded_hook",
          "contrast_twist", "negation", "has_specific_number", "has_age", "has_time_period", "subject_persona",
          "specificity", "clarity", "curiosity"]:
    g = defaultdict(list)
    for i in TT:
        v = tit[i].get(k)
        for x in (v if isinstance(v, list) else [v]): g[str(x)].append(perf[i])
    L += table(k, g, tb)
# placement of the free word + urgency/CTA words (text regex, on the raw title)
FW = re.compile(r"무료|공짜|나눔|드립니다|드려요|배포|증정|공유")
def place(t):
    m = FW.search(t)
    if not m: return "없음"
    br = re.search(r"[\[\(【][^\]\)】]*(무료|공짜|나눔|배포|증정|공유)[^\]\)】]*[\]\)】]", t)
    if br: return "괄호태그_앞" if br.start() < len(t) / 2 else "괄호태그_뒤"
    return "본문_앞10자" if m.start() < 10 else "본문_중간뒤"
g = defaultdict(list)
for i in TT: g[place(titles[i])].append(perf[i])
L += table("무료 단어 위치", g, tb)
# "[무료강의] N강" series titles confound the front-bracket cell: re-test without them
NS = [i for i in TT if "series_episode" not in str(tit[i].get("hook_type"))]
g = defaultdict(list)
for i in NS: g[place(titles[i])].append(perf[i])
L += table("무료 단어 위치 (시리즈 회차 제목 제외)", g, [perf[i] for i in NS])
REG = {"긴급(선착순|마감|종료|마지막|곧|오늘만|한정)": r"선착순|마감|종료|마지막|곧 |오늘만|한정",
       "행동유도(받아가|가져가|신청|댓글|다운)": r"받아가|가져가|신청|댓글|다운",
       "유료대비(유료|돈 ?주고|정가|상당|원짜리)": r"유료|돈 ?주고|정가|상당|원짜리",
       "전부(전부|다 |모두|100%)": r"전부|다 |모두|100%", "따옴표": r"[\"'“”‘’]", "물음표": r"\?"}
for name, rx in REG.items():
    g = {"있음": [perf[i] for i in TT if re.search(rx, titles[i])], "없음": [perf[i] for i in TT if not re.search(rx, titles[i])]}
    L += table(name, g, tb)
open(f"data/{prefix}_deep.md", "w", encoding="utf-8").write("\n".join(L))
print(f"thumbs {len(T)} titles {len(TT)} -> data/{prefix}_deep.md")
