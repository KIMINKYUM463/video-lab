"""First-30s structure from existing measurements only (no downloads, no Gemini calls).
Usage: python hook_structure.py [lab-work dir] [refs dir]   -> prints markdown table + tertile summary.
Opening type and first-graphic are KEYWORD HEURISTICS on Gemini text (0.5fps, ~2s resolution)."""
import json, re, sys, glob, os, statistics as st
W = sys.argv[1] if len(sys.argv) > 1 else __import__("os").path.expanduser("~/Desktop/shorts-templates/lab-work")
R = sys.argv[2] if len(sys.argv) > 2 else "D:/video-lab-work/refs"
GFX = re.compile(r"캡처|오버레이|그래픽|인포|B-?roll|목업|화면 ?녹화|UI|카드|다이어그램|차트|통장|인증|일러스트|플로우|리스트|실물|공문")
RESULT = re.compile(r"실적|수익|인증|결과물|통장|매출|정산|증빙|증명|입금|연봉|억|만 ?원")
TEASE = re.compile(r"예고|티징|미리보기|PREVIEW|결말|결론부터|맛보기|하이라이트|프로그램 뿌릴|제시 후")
QUEST = re.compile(r"의문|질문|\?|반문|도발")

def load(p):
    return json.load(open(p, encoding="utf8")) if os.path.exists(p) else None

def opening(r):
    if "hook_structure" in r:
        h = r["hook_structure"]; first = re.split(r"->|→", h)[0]
    else:
        first = r["first_frame_t0_8"]["first_spoken_line"] + " " + " ".join(r["editing_notes"][:1]); h = first
    # order: question > teaser > result; classified on first beat, teaser also on whole line
    if QUEST.search(first): return "question"
    if TEASE.search(first) or (TEASE.search(h) and not RESULT.search(first)): return "teaser"
    if RESULT.search(first): return "result"
    return "other"

def first_gfx(r):
    if "scenes" in r:
        for s in r["scenes"]:
            if GFX.search(s.get("what_on_screen", "") + s.get("technique", "")): return s["t"]
        return None
    ts = [x["t0"] for x in r["screen_recordings"] + r["question_or_title_cards"]]
    if GFX.search(r["first_frame_t0_8"]["what_on_screen"]): ts.append(0)
    return min(ts) if ts else None

def rows():
    for d in sorted(glob.glob(f"{W}/*/gemini_0.0-120.0.json")):
        v = os.path.basename(os.path.dirname(d)); r = load(d)["result"]
        wd = load(f"{W}/{v}/words.json"); fr = load(f"{W}/{v}/frames.json"); info = load(f"{R}/{v}.info.json")
        fw = None
        if wd:
            ws = [w["t0"] for s in wd["segments"] for w in s["words"]]; fw = min(ws) if ws else None
        c = {}
        if fr:
            for kind, f in (("scene", lambda x: x["kind"] == "scene"), ("all", lambda x: True)):
                cs = [x["t"] for x in fr["cuts"] if f(x)]
                for k, (a, b) in {"0-10": (0, 10), "10-30": (10, 30), "30-120": (30, 120)}.items():
                    c[f"{kind}{k}"] = round(sum(a <= t < b for t in cs) / (b - a) * 10, 2)
        yield dict(v=v, views=info and info.get("view_count"), fw=fw, gfx=first_gfx(r), op=opening(r), **c)

def med(xs):
    xs = [x for x in xs if x is not None]
    return (round(st.median(xs), 2), len(xs)) if xs else (None, 0)

if __name__ == "__main__":
    rs = list(rows())
    print("| video | views | 1st word s | 1st gfx s | hard cuts/10s 0-10 | 10-30 | 30-120 | all-change/10s 0-10 | 10-30 | 30-120 | opening |\n|--|--|--|--|--|--|--|--|--|--|--|")
    g = lambda r, k: r.get(k, "-")
    for r in rs:
        print(f"| {r['v']} | {r['views'] or '-'} | {r['fw'] if r['fw'] is not None else '-'} | {r['gfx'] if r['gfx'] is not None else '-'} | {g(r,'scene0-10')} | {g(r,'scene10-30')} | {g(r,'scene30-120')} | {g(r,'all0-10')} | {g(r,'all10-30')} | {g(r,'all30-120')} | {r['op']} |")
    def summ(name, sub):
        print(f"\n{name} (n={len(sub)}):", {k: med([r.get(k) for r in sub]) for k in ["fw", "gfx", "scene0-10", "scene10-30", "scene30-120", "all0-10", "all10-30", "all30-120"]})
        print("  opening:", {o: sum(r["op"] == o for r in sub) for o in ["result", "teaser", "question", "other"]})
    summ("ALL", rs)
    vs = sorted([r for r in rs if r["views"]], key=lambda r: r["views"]); n = len(vs) // 3
    summ(f"TOP third views>={vs[-n]['views']}", vs[-n:]); summ(f"BOTTOM third views<={vs[n-1]['views']}", vs[:n])
    assert all(r["op"] in ("result", "teaser", "question", "other") for r in rs)
