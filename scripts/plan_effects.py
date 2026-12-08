"""화면 효과 자동 배치 제안 (docs/PLAN_EFFECTS.md). 렌더·Whisper 안 씀: 이미 있는 자막(subs)·단어 시각만 읽는다.

python scripts/plan_effects.py <props.json> [--words words.json --offset -8.933] [--questions q.txt] [--hook] [-o out.json]
  props.json : 편집 build 의 구간 props (subs·cams·clips). subs 는 [{"t0","t1","text"}].
  words.json : vlab words 결과(선택). offset = props 시각 - words 시각 (예: D.mp4 words → 서론 시각이면 -8.933).
  q.txt      : 질문지(한 줄에 질문 하나, 선택). 자막이 비는 구간(진행자 목소리)에 순서대로 질문 카드.
  --hook     : 후킹 구간이면 가장 큰 금액 하나로 거대 글씨, 범퍼 안 넣음.
출력: events(확신 높은 것만, build 에 그대로 붙여 넣기) + auto(이유·확신도) + review(사람·Claude 가 판단할 후보).
원칙: 화면 글은 자막 글자를 잘라 쓰기만 한다(바꿔 쓰기·새 숫자 금지). 시각은 그 단어가 처음 나온 시각.
"""
import argparse, json, re, sys
from pathlib import Path

FPS = 30
PANELS = {"checklist", "stack", "stepbar", "table", "chips", "compare"}  # 같은 시간에 하나만
MAX_PANELS_PER_MIN = 3
NUM_KO = {"일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "육": 6, "칠": 7, "팔": 8, "구": 9, "십": 10, "백": 100, "천": 1000}
MONEY = re.compile(r"(?:\d[\d,]*(?:\.\d+)?\s*(?:~\s*\d[\d,]*\s*)?(?:억|천만|백만|만)?\s*원|[일이삼사오육칠팔구십백천]+\s*(?:억|천만|백만|만)\s*원)")
QTY = re.compile(r"\d[\d,]*(?:\s*~\s*\d[\d,]*)?\s*(?:시간|분|초|개월|달|년|배|%|개|건)")
ORDINAL = re.compile(r"^(첫째|첫\s*번째|둘째|두\s*번째|셋째|세\s*번째|넷째|네\s*번째|마지막으로|그\s*다음에?)")
CHANGE = re.compile(r"(처음|예전|이전|원래|초기)")
CLAIM = re.compile(r"(저는|제가)")
GENERIC = {"하고", "있고", "되고", "그리고", "않고", "같고"}
STRONG = re.compile(r"(\d|압도적|확실|직접|무조건|절대|전부|처음부터)")
INTRO = re.compile(r"(?:저는\s+)?(?:.*\s)?(\S+?)(?:라고|이라고)\s*합니다|저는\s+(\S+?)입니다")
TOOLS = re.compile(r"(캡컷|유튜브|인스타그램|틱톡|스레드|네이버|쿠팡|챗\s?GPT|ChatGPT|클로드|Claude|제미나이|Gemini|미드저니|스마트\s?스토어)")


def money_value(s):
    """순위용 금액(원). 표시 글자는 늘 원문 그대로 쓴다."""
    s = s.replace(",", "").replace(" ", "")
    m = re.match(r"(\d+(?:\.\d+)?)(?:~\d+)?(억|천만|백만|만)?원", s)
    if m:
        return float(m.group(1)) * {"억": 1e8, "천만": 1e7, "백만": 1e6, "만": 1e4, None: 1}[m.group(2)]
    m = re.match(r"([일이삼사오육칠팔구십백천]+)(억|천만|백만|만)원", s)
    if not m:
        return 0
    n, cur = 0, 0
    for ch in m.group(1):
        v = NUM_KO[ch]
        if v >= 10:
            n += (cur or 1) * v; cur = 0
        else:
            cur = v
    n += cur
    return n * {"억": 1e8, "천만": 1e7, "백만": 1e6, "만": 1e4}[m.group(2)]


def tokens(subs, words=None, offset=0.0):
    """자막을 단어로 나누고 시각을 붙인다. words 가 있으면 1초 안의 같은 글자 단어 시각, 없으면 글자 수 비례 추정(est=True)."""
    norm = lambda w: re.sub(r"[^\w~%]", "", w)
    ws = [(norm(w["w"]), w["t0"] + offset) for seg in (words or {}).get("segments", []) for w in seg["words"]]
    out = []
    for i, s in enumerate(subs):
        parts = s["text"].split()
        total = sum(len(p) for p in parts) or 1
        acc = 0
        for p in parts:
            guess = s["t0"] + (s["t1"] - s["t0"]) * acc / total
            acc += len(p)
            near = [t for w, t in ws if w and (w.startswith(norm(p)[:2]) or norm(p).startswith(w[:2])) and abs(t - guess) < 1.0]
            t = min(near, key=lambda t: abs(t - guess)) if near else guess
            out.append({"w": p, "t": round(max(s["t0"], min(t, s["t1"])), 3), "sub": i, "est": not near})
    return out


def next_cut(cams, t):
    later = [c["t"] for c in cams or [] if c["t"] > t + 1e-6]
    return min(later) if later else None


def plan(props, words=None, offset=0.0, questions=None, hook=False):
    subs, cams, clips = props["subs"], props.get("cams", []), props.get("clips", [])
    tok = tokens(subs, words, offset)
    cand = []  # (event, why, conf)

    def end_before_cut(t_last, t_end):
        c = next_cut(cams, t_last)
        return round(min(t_end, c - 1 / FPS) if c else t_end, 3)

    def end_before_gap(t_last, t_end):  # 체크리스트 외 패널은 컷을 넘어도 되지만 다음 질문(자막 빈 구간) 전에 끝낸다
        g = [a["t1"] for a, b in zip(subs, subs[1:]) if b["t0"] - a["t1"] >= 2 and a["t1"] > t_last]
        return round(min([t_end] + g[:1]), 3)

    def first_time(si, phrase):
        head = phrase.split()[0]
        for x in tok:
            if x["sub"] >= si and x["w"].startswith(head):
                return x["t"]
        return subs[si]["t0"]

    # 1) 이름 카드: 처음 자기소개 문장
    for i, s in enumerate(subs[:6]):
        joined = " ".join(x["text"] for x in subs[max(0, i - 1):i + 1])
        m = INTRO.search(joined)
        if m:
            name = (m.group(1) or m.group(2)).rstrip("이")
            t0 = subs[max(0, i - 1)]["t0"]
            cand.append(({"type": "namecard", "t0": t0, "t1": end_before_cut(t0, s["t1"]), "name": name, "role": "", "tag": "게스트"},
                         f"자기소개 '{joined}'", 0.9 if name in joined else 0.5))
            break

    # 2) 나열: 쉼표 목록(짧은 명사 3개 이상) → chips, 서수·'~고' 연쇄 → checklist
    i = 0
    while i < len(subs):
        if "," not in subs[i]["text"]:
            i += 1; continue
        j, items = i, []
        # 목록은 쉼표로 끝난 자막의 다음 자막까지만 이어진다
        while j < len(subs) and subs[j]["t0"] - subs[i]["t0"] < 10 and (j == i or subs[j - 1]["text"].rstrip().endswith(",")):
            items += [(j, p.strip()) for p in re.split(r",\s*", subs[j]["text"]) if p.strip() and len(p.strip()) <= 8]
            j += 1
        uniq = list(dict.fromkeys(p for _, p in items))
        if len(uniq) >= 3:
            its = []
            for p in uniq:
                sj = next(a for a, b in items if b == p)
                its.append({"text": p, "t": first_time(sj, p)})
            t0 = its[0]["t"]
            cand.append(({"type": "chips", "t0": t0, "t1": end_before_gap(its[-1]["t"], its[-1]["t"] + 4), "title": "", "items": its, "side": "right"},
                         "쉼표로 나열한 짧은 말 " + ", ".join(uniq), 0.8))
            i = max(i + 1, max(a for a, _ in items) + 1)
            continue
        i += 1
    VERB = lambda w: (w.endswith("고") and w not in GENERIC and not w.endswith("이고") and len(w) >= 2) or ORDINAL.match(w)
    k = 0
    while k < len(tok):
        chain = [k]
        for m in range(k + 1, len(tok)):
            if tok[m]["t"] - tok[chain[-1]]["t"] > 3:
                break
            if VERB(tok[m]["w"]):
                chain.append(m)
        if VERB(tok[k]["w"]) and len(chain) >= 3:
            items, prev = [], -1
            for c in chain:  # 항목 글 = 그 동사와 앞의 말(최대 2단어, 앞 항목 다음부터)을 자막에서 잘라 씀
                start = max(prev + 1, c - 2)
                items.append({"text": " ".join(tok[x]["w"] for x in range(start, c + 1)).rstrip(","), "key": tok[c]["w"], "t": tok[start]["t"]})
                prev = c
            t1 = end_before_cut(items[-1]["t"], items[-1]["t"] + 3)
            if t1 - items[-1]["t"] >= 1.0:
                cand.append(({"type": "checklist", "t0": round(items[0]["t"] - 0.5, 3), "t1": t1, "title": "", "items": items, "side": "right"},
                             "3초 간격 안에 이어지는 '~고'·서수 " + str(len(items)) + "개", 0.6))
            k = chain[-1] + 1
            continue
        k += 1

    # 3) 단계 바: '구조' 로 끝나는 설명 앞 8초의 '~하면/~서' 절
    for i, s in enumerate(subs):
        if "구조" in s["text"]:
            idx = [n for n, x in enumerate(tok) if s["t1"] - 8 <= x["t"] and x["sub"] < i and re.search(r"(면|서|니다)$", x["w"]) and x["w"] != "그래서"]
            st, prev, seen = [], -1, set()
            for n in idx:
                start = max(prev + 1, n - 3, next(m for m, x in enumerate(tok) if s["t1"] - 8 <= x["t"]))
                if tok[start]["w"] not in seen:
                    seen.add(tok[start]["w"])
                    st.append({"text": " ".join(tok[x]["w"] for x in range(start, n + 1)), "t": tok[start]["t"]})
                prev = n
            if len(st) >= 3:
                cand.append(({"type": "stepbar", "t0": st[0]["t"], "t1": end_before_gap(st[-1]["t"], s["t1"]), "steps": st},
                             f"'{s['text']}' 앞의 순서 있는 절 {len(st)}개", 0.4))

    # 4) 숫자: 돈이 바뀌는 이야기 → table, 시간·양 비교 → compare 후보, 후킹 최대 금액 → bigtype
    money = [(i, m.group(0)) for i, s in enumerate(subs) for m in MONEY.finditer(s["text"])]
    used = set()
    for a, (i, amt) in enumerate(money):
        if i in used:
            continue
        group = [(j, x) for j, x in money[a:] if subs[j]["t0"] - subs[i]["t0"] <= 8]
        if len(group) >= 2:
            ctx = " ".join(subs[k]["text"] for k in range(max(0, i - 1), group[-1][0] + 1))
            mk = CHANGE.search(ctx)
            rows = []
            for j, x in group:
                lab = CHANGE.search(subs[j]["text"])
                rows.append({"cells": [lab.group(1) if lab else "", x], "t": first_time(j, x)})
            rows[max(range(len(rows)), key=lambda r: money_value(rows[r]["cells"][1]))]["hi"] = True
            t1 = end_before_gap(rows[-1]["t"], rows[-1]["t"] + 4)
            ev = {"type": "table", "t0": subs[group[0][0]]["t0"], "t1": t1, "title": "", "cols": ["", "금액"], "rows": rows}
            cand.append((ev, "8초 안에 말한 금액 " + ", ".join(x for _, x in group) + (f", 변화 표시어 '{mk.group(1)}'" if mk else ", 변화 표시어 없음"),
                         0.7 if mk else 0.35))
            used.update(j for j, _ in group)
    for i, s in enumerate(subs):
        q = QTY.findall(s["text"])
        if q and i + 1 < len(subs):
            q2 = QTY.findall(subs[i + 1]["text"]) or (QTY.findall(subs[i + 2]["text"]) if i + 2 < len(subs) else [])
            if q2 and re.search(r"(예전|요즘|지금|전에|이제)", s["text"] + subs[i + 1]["text"]):
                cand.append(({"type": "compare", "t0": s["t0"], "t1": end_before_gap(s["t0"], s["t0"] + 5),
                              "left": {"title": "", "value": q[0]}, "right": {"title": "", "value": q2[0]}, "winner": "right",
                              "tw": first_time(i + 1, q2[0]), "side": "right"}, f"대비되는 양 '{q[0]}' → '{q2[0]}'",
                             0.65 if re.search(r"(예전|전에)", s["text"]) and re.search(r"(요즘|지금|이제)", subs[i + 1]["text"]) else 0.45))
    if hook and money:
        i, amt = max(money, key=lambda m: money_value(m[1]))
        cand.append(({"type": "bigtype", "t0": first_time(i, amt), "t1": subs[i]["t1"], "text": amt, "sub": "", "top": 560},
                     f"후킹에서 가장 큰 금액 '{amt}'", 0.8))

    # 5) 카드 쌓기: '저는/제가' + 숫자·강한 말 문장, 끝부분 잘라 쓰기, 25초 안에 2개 이상일 때만
    claims = []
    for i, s in enumerate(subs):
        txt = s["text"]
        bold = re.search(r"(압도적|확실|무조건|절대)", txt) and re.search(r"(요|다)[.!]?$", txt)
        if (CLAIM.search(txt) and STRONG.search(txt)) or bold:
            cut = txt[CLAIM.search(txt).start():].strip() if CLAIM.search(txt) else txt.strip()
            claims.append({"name": "", "text": cut, "key": next(w for w in cut.split() if STRONG.search(cut).group(0) in w), "t": first_time(i, cut)})
    for a, c in enumerate(claims):
        grp = [x for x in claims[a:] if x["t"] - c["t"] <= 25]
        if len(grp) >= 2 and not any(e["type"] == "stack" and e["t0"] <= c["t"] <= e["t1"] for e, _, _ in cand):
            cand.append(({"type": "stack", "t0": round(grp[0]["t"] - 0.5, 3), "t1": end_before_gap(grp[-1]["t"], grp[-1]["t"] + 6), "items": grp[:3]},
                         f"출연자 강한 1인칭 발언 {len(grp)}개(원문 잘라 씀)", 0.5))

    # 6) 질문 카드: 자막이 비는 2초 이상 구간 = 진행자 목소리 자리
    gaps = [(0.0, subs[0]["t0"])] if subs and subs[0]["t0"] >= 2 else []
    gaps += [(a["t1"], b["t0"]) for a, b in zip(subs, subs[1:]) if b["t0"] - a["t1"] >= 2]
    if questions:
        conf = 0.8 if len(gaps) == len(questions) else 0.3
        for n, ((g0, g1), q) in enumerate(zip(gaps, questions), 1):
            cut = next_cut(cams, g1 - 0.2)
            t1 = cut if cut and abs(cut - g1) < 0.3 else g1
            cand.append(({"type": "question", "t0": round(g0, 3), "t1": round(t1, 3), "n": n, "text": q, "part": ""},
                         f"자막 빈 구간 {g0:.2f}~{g1:.2f}초 = 질문 {n}" + ("" if conf > 0.5 else f" (빈 구간 {len(gaps)}개 ≠ 질문 {len(questions)}개)"), conf))

    # 7) 범퍼·컷 전환·로고
    if not hook:
        cand.append(({"type": "bumper", "t0": 0.0, "t1": 0.9, "name": props.get("channel", "AI윙스랩")}, "본편 시작", 0.9))
    for a, b in zip(clips, clips[1:]):
        if a["src"] != b["src"]:
            t1 = next_cut(cams, b["start"]) or b["start"] + b["dur"]
            cand.append(({"type": "xfade", "t0": b["start"], "t1": round(t1, 3), "d": 0.2, "zoom": 0.04}, f"다른 촬영분 {a['src']} → {b['src']}", 0.7))
    for x in tok:
        m = TOOLS.search(x["w"])
        if m:
            cand.append(({"type": "brand", "t0": x["t"], "t1": round(x["t"] + 1.5, 3), "logo": "", "name": m.group(1)},
                         f"툴·회사 이름 '{m.group(1)}' — 로고 사용 권한이 있을 때만", 0.2))

    # 밀도·겹침: 확신 높은 순으로, 패널은 같은 시간에 하나·분당 3개까지, 이름 카드와 로고 동시 금지
    auto, review, taken = [], [], []
    for ev, why, conf in sorted(cand, key=lambda c: -c[2]):
        clash = ev["type"] in PANELS and any(o["type"] in PANELS and ev["t0"] < o["t1"] and o["t0"] < ev["t1"] for o in taken)
        dense = ev["type"] in PANELS and sum(1 for o in taken if o["type"] in PANELS and abs(o["t0"] - ev["t0"]) < 60) >= MAX_PANELS_PER_MIN
        name_clash = ev["type"] == "brand" and any(o["type"] == "namecard" and ev["t0"] < o["t1"] and o["t0"] < ev["t1"] for o in taken)
        needs = [k for k in ("title", "role", "logo", "part", "sub") if k in ev and ev[k] == ""]
        if conf >= 0.6 and not (clash or dense or name_clash):
            taken.append(ev)
            auto.append({"event": ev, "why": why, "conf": conf, "fill": needs})
        else:
            reason = "겹침" if clash else "밀도 초과" if dense else "이름 카드와 동시" if name_clash else "확신 낮음"
            review.append({"event": ev, "why": why, "conf": conf, "skip": reason})
    auto.sort(key=lambda a: a["event"]["t0"]); review.sort(key=lambda a: a["event"]["t0"])
    return {"events": [a["event"] for a in auto], "auto": auto, "review": review,
            "not_planned": ["canvas·marker(이미지·좌표 필요)", "진행자 자막 색(출연자가 말하지 않는 화면인지 눈으로 확인 필요)"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("props"); ap.add_argument("--words"); ap.add_argument("--offset", type=float, default=0.0)
    ap.add_argument("--questions"); ap.add_argument("--hook", action="store_true"); ap.add_argument("-o")
    a = ap.parse_args()
    props = json.loads(Path(a.props).read_text(encoding="utf-8"))
    words = json.loads(Path(a.words).read_text(encoding="utf-8")) if a.words else None
    qs = [l.strip() for l in Path(a.questions).read_text(encoding="utf-8").splitlines() if l.strip()] if a.questions else None
    out = json.dumps(plan(props, words, a.offset, qs, a.hook), ensure_ascii=False, indent=1)
    if a.o:
        Path(a.o).write_text(out, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8"); print(out)


if __name__ == "__main__":
    main()
