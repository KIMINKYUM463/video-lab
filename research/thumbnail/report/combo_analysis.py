"""Thumbnail x title combos for one prefix. python combo_analysis.py <prefix> -> data/<prefix>_combo.md
Uses videos with both a vision tag and a title tag; image md5 dedupe; median perf of the combo vs all others."""
import csv, glob, hashlib, json, sys, statistics as st
from scipy.stats import mannwhitneyu
prefix = sys.argv[1]
perf = {r["video_id"]: float(r["perf"]) for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig"))}
man = {i["video_id"]: i["file"] for i in json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8"))}
def load(kind):
    out = {}
    for f in glob.glob(f"data/tags/*_{kind}_*.jsonl"):
        for l in open(f, encoding="utf-8"):
            try: d = json.loads(l); out[d["video_id"]] = d
            except Exception: pass
    return out
vis, tit = load("vision"), load("title")
ids, seen = [], set()
for v in man:
    if v in vis and v in tit and v in perf:
        h = hashlib.md5(open(man[v], "rb").read()).hexdigest()
        if h not in seen: seen.add(h); ids.append(v)
TH = {"공개 프레임": lambda d: d.get("reveal_framing") is True,
      "앱·툴 화면": lambda d: d.get("offer_object_visible") == "app_tool_ui",
      "PDF 표지": lambda d: d.get("offer_object_visible") == "pdf_ebook_cover",
      "형광펜 띠": lambda d: d.get("text_box") == "highlight_bar",
      "굵기5": lambda d: d.get("font_weight") == 5,
      "얼굴 있음": lambda d: (d.get("n_faces") or 0) > 0,
      "숫자": lambda d: d.get("has_number_in_text") is True,
      "궁금증 4+": lambda d: (d.get("curiosity_gap") or 0) >= 4}
TT = {"결과 증명": lambda d: "result_proof" in (d.get("hook_type") or []),
      "부정어": lambda d: d.get("negation") is True,
      "2인칭": lambda d: d.get("voice") == "second_person",
      "how_to": lambda d: "how_to" in (d.get("hook_type") or []),
      "비밀·내부자": lambda d: "insider_secret" in (d.get("hook_type") or []),
      "시리즈 회차": lambda d: "series_episode" in (d.get("hook_type") or []),
      "템플릿·툴 제공": lambda d: d.get("offer_type") in ("template", "tool_site"),
      "강의 제공": lambda d: d.get("offer_type") == "course_lecture"}
star = lambda p: "★" if p < .01 else "☆" if p < .05 else ""
rows = []
for a, fa in TH.items():
    for b, fb in TT.items():
        g = [perf[i] for i in ids if fa(vis[i]) and fb(tit[i])]
        o = [perf[i] for i in ids if not (fa(vis[i]) and fb(tit[i]))]
        if len(g) < 15: continue
        p = mannwhitneyu(g, o).pvalue
        rows.append((st.median(g) / st.median(o), a, b, len(g), st.median(g), p))
rows.sort(reverse=True)
L = [f"# 썸네일 × 제목 조합: {prefix}", "", f"썸네일·제목 태그가 둘 다 있는 영상 {len(ids)}개(이미지 중복 제거). 조합 vs 나머지, n≥15.", "",
     "| 썸네일 | 제목 | n | 중앙 perf | vs 나머지 | p |", "|---|---|---|---|---|---|"]
L += [f"| {a} | {b} | {n} | {m:.2f} | {r:.2f}x | {p:.2g} {star(p)} |" for r, a, b, n, m, p in rows]
open(f"data/{prefix}_combo.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print(len(ids), "videos", len(rows), "combos")

# within one title offer type: which thumbnail cue lifts it (cue present vs absent inside the same offer)
L = ["", "## 같은 제목 유형 안에서 썸네일 요소 효과 (있음 vs 없음)", "", "| 제목 유형 | 썸네일 요소 | 있음 n | 있음 중앙 | 없음 중앙 | 배수 | p |", "|---|---|---|---|---|---|---|"]
for b, fb in TT.items():
    sub = [i for i in ids if fb(tit[i])]
    for a, fa in TH.items():
        g = [perf[i] for i in sub if fa(vis[i])]; o = [perf[i] for i in sub if not fa(vis[i])]
        if len(g) < 10 or len(o) < 10: continue
        p = mannwhitneyu(g, o).pvalue
        if p < .05: L.append(f"| {b} | {a} | {len(g)} | {st.median(g):.2f} | {st.median(o):.2f} | {st.median(g) / st.median(o):.2f}x | {p:.2g} {star(p)} |")
open(f"data/{prefix}_combo.md", "a", encoding="utf-8").write("\n".join(L) + "\n")
