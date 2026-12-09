# Benchmark gallery: top/bottom free-offer thumbnails with their design spec -> skill reference
import csv, glob, json, sys
prefix, out = sys.argv[1], sys.argv[2]
rows = {r["video_id"]: r for r in csv.DictReader(open(f"data/{prefix}_feat.csv", encoding="utf-8-sig"))}
man = {m["video_id"] for m in json.load(open(f"thumbs/{prefix}/manifest.json", encoding="utf-8"))}
vis = {}
for f in sorted(glob.glob("data/tags/*_vision_*.jsonl")):
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l); vis[d["video_id"]] = d
        except Exception: pass
T = [i for i in man if i in vis and i in rows and int(float(rows[i]["views"])) >= 5000]
T.sort(key=lambda i: -float(rows[i]["perf"]))
def spec(v):
    s = [f'{v.get("font_family")}/w{v.get("font_weight")}', f'자간 {v.get("letter_spacing")}', f'행간 {v.get("line_spacing")}',
         f'외곽선 {v.get("text_outline")}({v.get("outline_px_ratio")}%)', f'그림자 {v.get("text_shadow")}',
         f'색 {v.get("text_main_color")}+{v.get("text_accent_color")}', f'위치 {v.get("text_position")}',
         f'레이아웃 {v.get("layout")}', f'배경 {v.get("background_type")}']
    cues = [k for k in ["free_word_in_thumb", "reveal_framing", "value_anchor", "result_proof_visual", "how_to_get_cue", "scarcity_cue", "giver_present"] if v.get(k)]
    if v.get("offer_object_visible") not in (None, "none"): cues.append("실물:" + v["offer_object_visible"])
    return " · ".join(s), ", ".join(cues) or "-"
def block(ids, head):
    L = [f"\n## {head}\n", "| perf | 조회수 | 채널 | 썸네일 글자 | 디자인 | 리드마그넷 단서 |", "|---:|---:|---|---|---|---|"]
    seen = {}
    for i in ids:
        ch = rows[i]["channel"]
        if seen.get(ch, 0) >= 2: continue
        seen[ch] = seen.get(ch, 0) + 1
        v = vis[i]; s, c = spec(v)
        L.append(f'| {float(rows[i]["perf"]):.1f} | {int(float(rows[i]["views"])):,} | {ch} | {(v.get("text_ocr") or "(글자 없음)").replace("|","/")} | {s} | {c} |')
        if len(L) >= 43: break
    return L
L = ["# 무료 제공 영상 썸네일 벤치마크", "", f"대상: 무료 제공 영상 썸네일 {len(T)}장 (조회수 5천+). 채널당 최대 2장. perf = 조회수 ÷ 채널 중앙값.",
     "썸네일 파일: thumbs/<prefix>/ 아래 video_id.jpg. 유튜브에서 보려면 https://youtu.be/<video_id>"]
L += block(T, "상위 40 (평소보다 터진 썸네일)")
L += block([i for i in reversed(T) if float(rows[i]["perf"]) < 0.5], "하위 40 (평소보다 안 된 썸네일) — 비교용")
open(out, "w", encoding="utf-8").write("\n".join(L) + "\n"); print(len(T))
