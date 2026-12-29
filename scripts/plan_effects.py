"""화면 효과 자동 배치 제안 (docs/PLAN_EFFECTS.md). 렌더·Whisper 안 씀: 이미 있는 자막(subs)·단어 시각만 읽는다.

python scripts/plan_effects.py <props.json> [--words words.json --offset -8.933] [--questions q.txt] [--hook] [--audio 소리.wav --audio-offset 0] [-o out.json]
python scripts/plan_effects.py <props.json> --fix-cuts -o fixed_props.json   (0.4초 안 되는 샷 없애기, 카드 끝 컷은 카드 뒤로 숨김)
python scripts/plan_effects.py <hook폴더> <intro폴더> <outro폴더> --fix-sfx --sfx-dir <editor/sfx> -o <새 폴더>   (효과음 시각·크기·반복 정리. 폴더 = props.json·audio.json, 영상 순서대로)
  props.json : 편집 build 의 구간 props (subs·cams·clips). subs 는 [{"t0","t1","text"}].
  words.json : vlab words 결과(선택). offset = props 시각 - words 시각 (예: D.mp4 words → 서론 시각이면 -8.933).
  q.txt      : 질문지(한 줄에 질문 하나, 선택). 자막이 비는 구간(진행자 목소리)에 순서대로 질문 카드.
  --audio    : 구간 소리(선택, --words 필요). 체크·단계·표 줄·거대 글씨 시각을 STT 앞 무음·앞말 꼬리 뒤 실제 말소리 시작으로 옮긴다.
  --hook     : 후킹 구간이면 가장 큰 금액 하나로 거대 글씨, 범퍼 안 넣음.
출력: events(확신 높은 것만, build 에 그대로 붙여 넣기) + auto(이유·확신도) + review(사람·Claude 가 판단할 후보).
밀도·음량(T0073): short_gaps(events)·fix_gaps(events) = 카드 사이 1.5초(presets/density.json), crest_db(wav)·sfx_gain(level, crest) = 효과음 크기(presets/sfx_rules.json). 규칙 폴더는 환경 변수 VLAB_PRESETS 로 덮어쓴다.
원칙: 화면 글은 자막 글자를 잘라 쓰기만 한다(바꿔 쓰기·새 숫자 금지). 시각은 그 단어가 처음 나온 시각.
"""
import argparse, json, os, re, sys
from pathlib import Path

PRESETS = Path(os.environ.get("VLAB_PRESETS") or Path(__file__).resolve().parents[1] / "presets")  # 규칙은 presets/*.json (환경 변수로 덮어쓰기)
rules = lambda name: json.loads((PRESETS / name).read_text(encoding="utf-8"))

FPS = 30
PANELS = {"checklist", "stack", "stepbar", "scorebar", "countlist", "digits", "myth", "tip", "bars", "promptcard", "growth", "pip", "loop", "pile", "income", "table", "chips", "compare"}  # 같은 시간에 하나만
CENTER = {"pricetag", "define", "quad", "rank", "toolmap", "tier"}  # 화면 가운데(rank·toolmap·tier 는 화면 전체)를 다 쓰는 카드: 패널·서로와 같은 시간 금지 (dict·teaser 의 아래 띠 겹침은 효과가 렌더 때 직접 멈춘다. lens·click·factcheck 는 좌표·반론 판단이 필요해 자동 배치 안 함 — 겹침은 각 .tsx 가 멈춘다)
SLIDE_OK = {"qbar", "disclaimer", "redact", "xfade"}  # slide(화면 전체 슬라이드)와 같은 시간에 둘 수 있는 것 (Slide.tsx OK). slide·facecam·pick 은 자동 배치 안 함(줄 고르기·컷 판단·좌표가 필요)
FACE_BIG_BUSY = {"callout", "lens", "click", "pick", "marker", "box", "ring", "scan", "capture", "capchip", "keys", "pip"}  # facecam big 동안 금지: 화면 녹화를 가리키는 효과 (Face.tsx)
NOTIFY_OK = {"qbar", "disclaimer", "redact", "xfade"}  # notify(밤에 맡긴 요청 카드, 화면 전체)와 같은 시간에 둘 수 있는 것 + facecam left (Notify.tsx OK·facecam big 금지). msg·notify·frame 은 자동 배치 안 함(읽은 메시지 고르기·장면 판단·컷 판단)
MSG_BUSY = {"msg", "burst", "checklist", "stack", "countlist", "digits", "bars", "growth", "table", "compare", "flow", "chips", "panel", "promptcard", "define",
            "pricetag", "punch", "yearroll", "quad", "dict", "canvas", "split", "blurfill", "bigtype", "pip", "loop", "rank", "pile", "toolmap", "tier", "income", "slide", "notify", "frame", "titlecard", "chapter", "bumper"}  # 받은 메시지 말풍선 msg 와 같은 시간 금지 (Msg.tsx MSG_BUSY)
FRAME_BUSY = {"frame", "split", "blurfill", "quad", "canvas", "slide", "tier", "rank", "toolmap", "notify", "define", "punch", "yearroll", "promptcard", "teaser",
              "callout", "ring", "krw", "lens", "click", "pick", "marker", "box", "scan", "capture", "capchip", "keys", "burst", "factcheck", "msg"}  # 장면 틀 frame 과 같은 시간 금지 (Frame.tsx FRAME_BUSY + msg 쪽 MSG_BUSY 의 frame. 가림은 5f9a7ef 부터 금지 아님)
WIPE_BUSY = {"wipe", "chapter", "bumper", "titlecard", "flash"}  # 와이프 wipe 와 같은 시간 금지 (Wipe.tsx WIPE_BUSY). wipe 는 시각 t 하나 → wipe_span 으로 t∓0.25 (Wings derive 와 같음)
LAUGH_BUSY = {"checklist", "stack", "countlist", "digits", "bars", "growth", "table", "compare", "flow", "chips", "panel", "numswap", "promptcard", "define", "pricetag", "punch", "yearroll",
              "burst", "quad", "dict", "canvas", "split", "blurfill", "capture", "bigtype", "pip", "loop", "rank", "pile", "toolmap", "myth",  # Cycle.tsx SIDE_BUSY
              "msg", "laugh", "level", "preview", "title", "brand", "step", "timecall", "badge", "slide", "notify", "frame", "tier", "income", "teaser"}  # 'ㅋ·ㅎ' 글자 laugh (Laugh.tsx LAUGH_BUSY)
PREVIEW_BUSY = {"level", "title", "badge", "laugh", "preview"}  # 티저 '미리보기' 배지 preview (Preview.tsx PREVIEW_BUSY, pip 은 side:'left' 일 때만)
FULL_BUSY = {"quad", "rank", "tier", "toolmap"}  # 질문 바·고지·가림·xfade 말고 전부 멈추는 효과(Inset QUAD_OK·Rank·Tier·ToolMap OK) — 새 효과(wipe·laugh·preview)도 같은 시간이면 그쪽이 멈춤. wipe·laugh·preview 는 자동 배치 안 함(채널 색·웃음 듣기·티저 끝 컷)
CORNER = {"title", "brand", "step", "timecall", "badge", "level"}  # 위쪽 이름·단계 효과: level(왼쪽 위 배지)과 같은 시간 금지 (Level.tsx LEVEL_BUSY, 오른쪽 pip 은 됨)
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
        clash = any(clashes(ev, o) and ev["t0"] < o["t1"] and o["t0"] < ev["t1"] for o in taken)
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
    return {"events": [a["event"] for a in auto], "auto": auto, "review": review, "props": plan_props(props, [a["event"] for a in auto]),
            "not_planned": ["canvas·marker(이미지·좌표 필요)", "진행자 자막 색(출연자가 말하지 않는 화면인지 눈으로 확인 필요)"]}


def clashes(a, b):
    """두 효과를 같은 시간에 둘 수 없으면 True (시간 겹침은 부르는 쪽이 본다)."""
    if "slide" in (a["type"], b["type"]):  # 화면 전체 슬라이드: 질문 바·고지·가림·xfade 말고 전부
        return (b if a["type"] == "slide" else a)["type"] not in SLIDE_OK
    for x, y in ((a, b), (b, a)):
        if x["type"] == "notify":  # 요청 카드(Notify.tsx notifyCheck): 질문 바·고지·가림·xfade·facecam left 말고 전부
            return not (y["type"] in NOTIFY_OK or (y["type"] == "facecam" and y.get("mode") != "big"))
        if (x["type"] == "msg" and y["type"] in MSG_BUSY) or (x["type"] == "frame" and y["type"] in FRAME_BUSY):
            return True  # 아니면 아래 규칙으로(msg side:'left' + facecam left 는 Face.tsx 가 멈춤)
        if x["type"] in ("wipe", "laugh", "preview") and (y["type"] in FULL_BUSY or y["type"] in {"wipe": WIPE_BUSY, "laugh": LAUGH_BUSY, "preview": PREVIEW_BUSY}[x["type"]]
                                                         or (x["type"] == "preview" and y["type"] == "pip" and y.get("side") == "left")):
            return True
    if b["type"] == "facecam":
        a, b = b, a
    if a["type"] == "facecam":  # 얼굴 원 자리 바꾸기 (Face.tsx faceCheck): left = 왼쪽에 둔 효과(side:'left')·income 금지, big = 화면 가리키는 효과 금지
        return b["type"] == "facecam" or (b["type"] in FACE_BIG_BUSY if a.get("mode") == "big" else b.get("side") == "left" or b["type"] == "income")
    if b["type"] == "level":
        a, b = b, a
    if a["type"] == "level":  # 왼쪽 위 배지: 옆 패널·가운데 카드·왼쪽 위 효과와 금지, 오른쪽 pip 만 됨
        return b["type"] in PANELS | CENTER | CORNER and not (b["type"] == "pip" and b.get("side") != "left")
    return a["type"] in PANELS | CENTER and b["type"] in PANELS | CENTER


def plan_props(props, planned):
    """구간 전체에 거는 효과(batch4): 질문 바·성과 고지·로고 밑 태그. build props 에 그대로 넣는다."""
    evs = props.get("events", []) + planned
    shown = lambda e: json.dumps({k: v for k, v in e.items() if k not in ("type", "t0", "t1", "t", "tw")}, ensure_ascii=False)
    out = []
    qn = sum(1 for e in evs if e["type"] == "question")
    if qn >= 2:
        out.append({"key": "qbar", "value": True, "why": f"질문 카드 {qn}개 → 답변 동안 지금 질문을 하단 바에", "conf": 0.8})
    money = [e for e in evs if MONEY.search(shown(e))]
    if money:
        out.append({"key": "disclaimer", "value": True, "conf": 0.9,
                    "why": f"화면에 금액이 나오는 효과 {len(money)}개 ({', '.join(sorted({e['type'] for e in money}))}) 동안 성과 고지"})
    name = next((e["name"] for e in evs if e["type"] == "namecard" and e.get("name")), None)
    if name:  # 한 줄 소개는 편집 쪽이 정한다(제목·발화에서 잘라 씀) → 빈 칸으로 남김
        out.append({"key": "logoSub", "value": f" · {name}", "why": "로고 밑 이번 편 한 줄 태그 — 앞부분(편 소개)을 제목·발화에서 그대로 잘라 채워야 함 (\"3년 차\" 같은 바꿔 쓰기 금지)", "conf": 0.5, "fill": ["logoSub"]})
    return out


MIN_SHOT_S = 0.4  # scripts/check_video.py 와 같은 기준 (100만+ 인터뷰 최단 샷 0.5s)
CARD_FADE = {"question": (0.3, 0.25), "canvas": (0.3, 0.25)}  # 화면 전체를 덮는 카드: Wings.tsx useInOut(t0, t1, 들어옴, 걷힘)


def fix_cuts(props, min_s=MIN_SHOT_S):
    """0.4초 안 되는 샷 없애기 (T0072). 고친 props 사본과 고친 내용 목록을 돌려준다.
    7편: 카드가 t1-0.25~t1 에 걷히자마자 t1 에 카메라 복귀 컷, 0.12초 뒤 첫 문장 컷 → 걷힘 7프레임 + 4프레임 샷.
    카드: 카드 앞 샷은 카드가 다 덮일 때까지 그대로 두고, 카드가 덮인 동안(들어옴 끝+min_s) 한 번에 원본·카메라를
    카드 뒤 첫 샷으로 바꾼다 → 걷히면 바로 그 샷, 다음 컷은 걷힘 중간+min_s 이후.
    나머지: 하드 컷 두 개가 min_s 안이면 뒤 프리셋을 앞 시각으로 당겨 한 컷으로 합친다.
    shortcut: 원본이 끊기는 클립 경계(점프 컷)끼리의 간격은 보지 않음, 클립 점프 컷이 카메라 컷 근처에서 튀면 그때 넣는다."""
    import copy
    p = copy.deepcopy(props)
    cams, clips, notes = sorted(p.get("cams", []), key=lambda c: c["t"]), p.get("clips", []), []
    for e in sorted((e for e in p.get("events", []) if e["type"] in CARD_FADE), key=lambda e: e["t0"]):
        fi, fo = CARD_FADE[e["type"]]
        h = round(e["t0"] + fi + min_s, 3) if e["t0"] > 0.01 else e["t0"]  # 첫 카드(0초)는 앞 샷이 없다
        z = e["t1"] - fo / 2 + min_s  # 걷힘 중간에서 min_s 안에는 컷 금지
        if h > e["t1"] - fo - min_s:
            notes.append(f"{e['type']} {e['t0']}~{e['t1']}: 카드가 짧아 숨길 자리 없음 → 그대로")
            continue
        zone = [c for c in cams if e["t0"] - 0.05 <= c["t"] < z]
        if not zone or any(c.get("d", 0) > 0 for c in zone):
            continue
        cams = [c for c in cams if c not in zone] + [dict(zone[-1], t=h)]
        cams.sort(key=lambda c: c["t"])
        k = next((i for i, c in enumerate(clips) if i and abs(c["start"] - e["t0"]) < 0.02), None)
        if k is not None and h > e["t0"] and clips[k]["dur"] > h - e["t0"] + min_s:
            s = round(h - clips[k]["start"], 3)  # 카드 뒤에서 원본이 바뀌게: 앞 클립을 늘리고 카드 클립은 늦게 시작(원본 시각은 그대로 맞물림)
            clips[k - 1]["dur"] = round(clips[k - 1]["dur"] + s, 3)
            clips[k].update(start=h, srcStart=round(clips[k]["srcStart"] + s, 3), dur=round(clips[k]["dur"] - s, 3))
        notes.append(f"{e['type']} {e['t0']}~{e['t1']}: 컷 {[c['t'] for c in zone]} → 카드 뒤 {h} 한 번 (s={zone[-1]['s']})")
    i = 0
    while i < len(cams) - 1:
        a, b = cams[i], cams[i + 1]
        if a.get("d", 0) == 0 and b.get("d", 0) == 0 and b["t"] - a["t"] < min_s:
            notes.append(f"컷 {a['t']}·{b['t']} {b['t'] - a['t']:.2f}초 → {a['t']} 하나 (s={b['s']})")
            cams[i:i + 2] = [dict(b, t=a["t"])]
        else:
            i += 1
    p["cams"] = cams
    return p, notes


def short_gaps(events, R=None):
    """카드 사이 간격이 min_gap_between_graphics_s 미만인 곳 [(앞 카드 끝, 간격)]. 카드마다 비교한다: 맞닿은 카드(간격 0)를 하나로 합치면 못 잡는다(QC v3).
    R = presets/density.json 내용. 입력 events: {type,t0,t1}."""
    R = R or rules("density.json")
    out, end = [], None
    for a, b in sorted((e["t0"], e["t1"]) for e in events if e["type"] in R["counts_as_graphic"]):
        if end is not None and a - end < R["min_gap_between_graphics_s"] - 1e-6:
            out.append((round(end, 2), round(max(0.0, a - end), 2)))
        end = b if end is None else max(end, b)
    return out


def wipe_span(e):
    """wipe 는 컷 시각 t 하나만 받는다 → Wings derive 처럼 t0 = t−0.25, t1 = t+0.25 를 붙인 사본 (다른 효과는 그대로)."""
    return {**e, "t0": e["t"] - 0.25, "t1": e["t"] + 0.25} if e["type"] == "wipe" and "t0" not in e else e


def inner_times(e):
    """카드 안 단계·항목 시각 (끝을 이보다 앞으로 당길 수 없다)."""
    return [i["t"] for k in ("items", "steps", "rows") for i in e.get(k, []) if "t" in i] + ([e["tw"]] if "tw" in e else [])


def fix_gaps(events, R=None):
    """카드 사이 사람만 보이는 min_gap 초 확보 (presets/density.json gap_fix). events 를 제자리에서 고치고 바꾼 내용 목록을 돌려준다.
    질문 카드는 질문 소리에 고정 → 안 바꾼다. 앞 카드 끝 당기기(남는 길이 min_keep_s 이상, 안쪽 시각 안 자름)
    → 안쪽 시각 없는 카드는 다음 질문 카드 뒤로 → 안 되면 drop_order 앞쪽(덜 값진) 카드를 뺀다.
    shortcut: 안쪽 시각(items·steps)이 있는 카드는 옮기지 않는다, 필요하면 시각도 같이 옮기게."""
    R = R or rules("density.json")
    F = R["gap_fix"]; G, ORDER, notes = set(R["counts_as_graphic"]), F["drop_order"], []
    GAP = R["min_gap_between_graphics_s"] + F["frame_margin_s"]  # 프레임 반올림 여유
    while True:
        cards = sorted((e for e in events if e["type"] in G), key=lambda e: e["t0"])
        bad = next(((a, b) for a, b in zip(cards, cards[1:]) if b["t0"] - a["t1"] < GAP - F["frame_margin_s"] - 1e-6), None)
        if not bad:
            return notes
        a, b = bad
        if a["type"] != "question" and b["t0"] - GAP - a["t0"] >= F["min_keep_s"] and not any(t > b["t0"] - GAP for t in inner_times(a)):
            notes.append(f"{a['type']} {a['t0']}: 끝 {a['t1']} → {round(b['t0'] - GAP, 2)} (다음 {b['type']} 와 간격)")
            a["t1"] = round(b["t0"] - GAP, 2); continue
        x = b if a["type"] == "question" else a
        q = next((c for c in cards if c["t0"] > x["t0"] and c["type"] == "question"), None)
        if x["type"] != "question" and q and not inner_times(x):
            t0, dur = round(q["t1"] + GAP, 2), x["t1"] - x["t0"]
            nxt = next((c for c in cards if c["t0"] > q["t0"] and c is not x), None)
            if not nxt or nxt["t0"] - (t0 + dur) >= GAP:
                notes.append(f"{x['type']} {x['t0']}: 다음 질문 카드 뒤 {t0} 로 옮김")
                x["t0"], x["t1"] = t0, round(t0 + dur, 2); continue
        x = min((c for c in (a, b) if c["type"] != "question"), key=lambda c: ORDER.index(c["type"]) if c["type"] in ORDER else 99, default=None)
        if x is None:  # 질문 카드끼리 맞닿음: 고정이라 못 고친다
            notes.append(f"질문 카드 {a['t0']}·{b['t0']} 간격 부족: 고정이라 그대로")
            return notes
        notes.append(f"{x['type']} {x['t0']}: 뺌 (간격을 만들 수 없음)")
        events.remove(x)


def load_sfx(path):
    import subprocess, numpy as np
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", "48000", "-"],
                                        capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)


def crest_db(path):
    """효과음 파일의 crest = 스테레오 피크 - 최대 100ms RMS (dB). 파일마다 다르다(step 4.2, panel 11.8)."""
    return crest_from(load_sfx(path))


def crest_from(a, sr=48000):
    import numpy as np
    w = sr // 10
    return float(20 * np.log10(np.abs(a).max() / np.sqrt(np.convolve(a.mean(1) ** 2, np.ones(w) / w, "valid")).max()))


def sfx_gain(level_db, crest, R=None):
    """효과음 mix 크기 v: 목소리 대비 level_db(예 -10)가 되도록, 가정 9dB 대신 파일의 실제 crest 로 환산 (presets/sfx_rules.json gain).  강조음 목표는 gain.emphasis_level_db(-12~-8)."""
    g = (R or rules("sfx_rules.json"))["gain"]
    return round(10 ** ((level_db + crest - g["assumed_crest_db"] - g["k_db"]) / 20) / g["mix_norm"], 3)


def onset_from(a, sr=48000):
    """들리기 시작하는 시각(초) = 에너지 5% 지점. 서서히 커지는 소리는 파일 시작보다 한참 늦다(panel 0.245, gift 0.644, money 0.003)."""
    import numpy as np
    c = np.cumsum(a.mean(1).astype(np.float64) ** 2)
    return float(np.searchsorted(c, 0.05 * c[-1]) / sr)


# 편집기 project/tools/mix.py 의 ALIAS 와 같아야 한다 (옛 이름으로 적혀 있어도 실제로 나가는 파일을 잰다)
SFX_ALIAS = {"whoosh_big": "chapter", "pop": "name", "rep_add": "money", "pop_a": "item", "pop_b": "item", "pop_c": "item", "tick": "tick",
             "swish": "strike", "ding": "winner", "hon2_card": "panel", "whoosh": "broll", "sparkle": "gift", "thud": "stamp", "riser": "riser",
             "hon_tick": "step", "box": "box", "tap": "box", "key": "typing", "click": "click"}
sfx_file = lambda n: "earshot/" + SFX_ALIAS[n] if n in SFX_ALIAS else n
SFX_LATE_S = 0.12      # 들리는 시작이 화면보다 이보다 늦으면 당긴다 (OZ 9개 중 6개가 ±120ms 안)
SFX_SAME_S = 10        # 같은 소리는 이 안에 다시 안 쓴다 (7편 v5: 컷 휙이 17초에 5번 연달아)
SFX_MAX_10S = 3        # 10초 안 최대 (OZ 최다 3, 7편 첫 효과판은 6)


def sfx_anchors(props):
    """소리가 붙을 수 있는 화면 사건 [(시각, 효과 종류, 같은 카드 표시)]."""
    out = []
    for k, e in enumerate(props.get("events", [])):
        if e["type"] in ("xfade", "flash"):
            continue
        e = wipe_span(e)  # 와이프 소리는 원이 구석에서 나오는 t−0.25 에
        ts = [e["t0"]] + inner_times(e) + ([e["foot"]["t"]] if "t" in (e.get("foot") or {}) else [])
        if e["type"] == "subscribe":
            ts += [e["t0"] + 0.9, e["t0"] + 2.2]  # Wings.tsx Subscribe: 구독 눌림·종
        out += [(t, e["type"], k) for t in ts]
    return out + [(c["t"], "cam", f"cam{c['t']}") for c in props.get("cams", []) if c["t"] > 0.05]


def fix_sfx(sections, shape, R=None):
    """효과음 정리. sections = [(props, audio), ...] 영상 순서. audio["sfx"]([{t,n,v}])만 제자리에서 고치고 바꾼 내용 목록을 돌려준다.
    shape(파일 이름) → (crest dB, 들리기 시작하는 초). 파일이 없으면 None → 시각·크기는 그대로 둔다.
    1) 들리는 시작을 화면 사건에 맞춤 2) 강조음 상한보다 크면 줄임 3) 덜 중요한 것부터 뺌: 0.9초 안 겹침, 같은 소리 10초 안 반복, 10초 3개·1분 상한 넘음.
    질문 카드(질문마다 같은 소리 = 구조 표시)와 같은 카드 안 항목은 같은 소리를 허용한다."""
    R = R or rules("sfx_rules.json")
    G, top, notes, cand, off = R["global"], max(R["gain"]["emphasis_level_db"]), [], [], 0.0
    rank = {t: i for i, t in enumerate(G["priority"])}
    rank["chapter"] = rank["titlecard"]  # 장 카드 = 제목 카드와 같은 자리(구간 시작)
    for si, (props, audio) in enumerate(sections):
        anchors, cap = sfx_anchors(props), G["max_per_min"].get(props.get("style"), G["max_per_min"]["body"])
        for x in sorted(audio["sfx"], key=lambda x: x["t"]):
            sh = shape(sfx_file(x["n"]))
            heard = x["t"] + (sh[1] if sh else 0)
            dist = lambda a: min(abs(a[0] - x["t"]), abs(a[0] - heard))  # 이미 당겨 둔 소리도 제 사건을 찾게 (두 번 돌려도 같은 결과)
            d = min(map(dist, anchors), default=9)  # 카드와 컷이 한 프레임 안이면 카드에 붙은 소리
            at, typ, card = min((a for a in anchors if dist(a) <= min(d + 1 / FPS, 0.25)), key=lambda a: rank.get(a[1], 98 + (a[1] == "cam")),
                                default=(None, "", f"none{x['t']}"))
            if sh:
                crest, onset = sh
                if typ not in ("", "cam") and x["t"] + onset - at > SFX_LATE_S:
                    t = round(max(at - onset, -off), 3)  # 음수 = 앞 구간 끝에서 미리 시작 (mix.py 는 구간 시작 + t 로 놓는다)
                    if t < x["t"]:
                        notes.append(f"{si}:{x['t']:.2f} {x['n']}: {t} 로 당김 ({typ} 보다 {(x['t'] + onset - at) * 1000:.0f}ms 늦게 들림)")
                        x["t"] = t
                v = sfx_gain(top, crest, R)
                if x["v"] > v:
                    notes.append(f"{si}:{x['t']:.2f} {x['n']}: 크기 {x['v']} → {v} (목소리 대비 {top}dB 넘음)")
                    x["v"] = v
            cand.append((rank.get(typ, 98 + (typ == "cam")), off + x["t"], si, x, typ, (si, card), cap))
        off += props["durationInFrames"] / props["fps"] if "durationInFrames" in props else props["dur"]
    kept = []
    for c in sorted(cand, key=lambda c: c[:2]):
        _, t, si, x, typ, card, cap = c
        n = sfx_file(x["n"])

        def crowd(span, ks):  # t 를 포함하는 span 초 창에 든 카드 수의 최대 (같은 카드의 항목 소리는 1회로 셈)
            pts = [(k[1], k[5]) for k in ks] + [(t, card)]
            return max(len({b for s, b in pts if a <= s < a + span}) for a, _ in pts if a <= t < a + span)
        why = (f"다른 소리와 {G['min_gap_s']}초 안" if any(abs(t - k[1]) < G["min_gap_s"] - 1e-6 for k in kept)
               else f"같은 소리 {SFX_SAME_S}초 안" if typ not in ("question", "canvas") and any(sfx_file(k[3]["n"]) == n and k[5] != card and abs(t - k[1]) < SFX_SAME_S for k in kept)
               else f"10초에 {SFX_MAX_10S}개 넘음" if crowd(10, kept) > SFX_MAX_10S
               else f"1분 상한 {cap}개 넘음" if typ != "cam" and crowd(60, [k for k in kept if k[4] != "cam"]) > cap else "")
        if why:
            notes.append(f"{si}:{x['t']:.2f} {x['n']}: 뺌 ({typ or '화면 사건 없음'}, {why})")
        else:
            kept.append(c)
    for si, (_, audio) in enumerate(sections):
        audio["sfx"] = sorted((k[3] for k in kept if k[2] == si), key=lambda x: x["t"])
    return notes


TAIL_RULE = ((0.05, 0.45), (-0.05, 0.3))  # (쉼 뒤 남은 단어 길이 이상, 앞말 꼬리 길이 이하) 초. 7편에서 쉼 앞뒤를 따로 인식시켜 맞춘 값


def speech_start(audio, sr, t, end, stop):
    """STT 단어 [t, end] 의 실제 말 시작(초, audio 시각). STT 는 쉼 앞의 앞말 꼬리·무음을 뒤 단어에 붙인다: "벌었다가 / 월" 224.93 → 225.42.
    0.15초 넘는 첫 쉼이 단어 안에서 끝나고 쉼 앞 소리가 짧은 꼬리(TAIL_RULE)일 때만 쉼 뒤로 옮긴다.
    쉼이 단어 끝에서 끝나거나("됩니다 / 저는") 앞소리가 길면("신청 / 하시고") 그 단어를 말하고 쉰 것 → 그대로.
    shortcut: 0.45초 이하로 짧게 말한 단어가 스스로 쉬면 꼬리와 구분 못 한다, 그런 곳이 나오면 쉼 앞뒤를 따로 인식시켜 정한다."""
    import numpy as np
    hop = int(sr * 0.01)
    x = audio[max(int(t * sr), 0):max(int(stop * sr), 0)]
    if len(x) < hop * 20:
        return t
    d = 20 * np.log10(np.sqrt((x[:len(x) // hop * hop].reshape(-1, hop) ** 2).mean(1)) + 1e-9)
    floor = d.max() - 15  # 창 안 가장 큰 소리보다 15 dB 아래는 무음(배경음 포함)
    quiet = 0
    for i, on in enumerate(d >= floor):
        if not on:
            quiet += 1
        elif quiet >= 15:
            tail = i - quiet
            left = end - t - i * 0.01  # 쉼이 끝난 뒤 남은 단어 길이: 없으면 쉼 뒤는 다음 단어다
            return t + i * 0.01 if any(left >= a - 1e-6 and tail * 0.01 <= b + 1e-6 for a, b in TAIL_RULE) else t
        else:
            quiet = 0
    return t


def refine_onsets(events, audio, sr, offset=0.0, words=None, words_offset=0.0):
    """말에 맞춰 켜지는 시각(항목·단계·표 줄·비교 승자·거대 글씨)이 STT 단어 시작이면 실제 말 시작(speech_start)으로 옮긴다.
    단어 끝(t1)을 모르면 짧은 단어 뒤 쉼과 구분할 수 없어 옮기지 않는다.
    audio: 모노 float 배열(시각 = props 시각 + offset). words: vlab words(words 시각 + words_offset = props 시각)."""
    span = [(w["t0"] + words_offset, w["t1"] + words_offset) for seg in (words or {}).get("segments", []) for w in seg["words"] if "t1" in w]
    for e in events:
        its = [(i, "t") for k in ("items", "steps", "rows") for i in e.get(k, []) if "t" in i]
        its += [(e, "tw")] if "tw" in e else []
        its += [(e, "t0")] if e["type"] == "bigtype" else []
        for k, (it, key) in enumerate(its):
            t = it[key]
            start, end = min(span, key=lambda w: abs(w[0] - t), default=(9e9, 0))
            if abs(start - t) > 0.05:  # 손으로 맞췄거나 단어 시작이 아닌 시각은 건드리지 않는다
                continue
            nxt = its[k + 1][0][its[k + 1][1]] if k + 1 < len(its) else end + 0.5
            new = speech_start(audio, sr, t + offset, end + offset, min(end + 0.5, nxt if nxt > t else end + 0.5) + offset) - offset
            if new > t + 0.005:
                it[key] = round(new, 2)
    return events


def load_audio(path, sr=16000):
    import subprocess, numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32), sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("props", nargs="+", help="구간 props.json 하나. --fix-sfx 는 구간 폴더 여러 개(영상 순서)"); ap.add_argument("--words"); ap.add_argument("--offset", type=float, default=0.0)
    ap.add_argument("--questions"); ap.add_argument("--hook", action="store_true"); ap.add_argument("-o")
    ap.add_argument("--audio", help="구간 소리(wav·mp4). --words 와 함께 주면 말에 맞춘 효과 시각을 실제 말소리 시작으로 옮긴다")
    ap.add_argument("--audio-offset", type=float, default=0.0, help="소리 시각 = props 시각 + 이 값")
    ap.add_argument("--fix-cuts", action="store_true", help="배치 대신 0.4초 안 되는 샷을 없앤 props 를 낸다 (cams·clips 만 바뀜)")
    ap.add_argument("--fix-sfx", action="store_true", help="구간 폴더들의 audio.json 효과음을 정리해 -o 폴더에 쓴다 (원본은 그대로)")
    ap.add_argument("--sfx-dir", help="효과음 폴더 (편집기 editor/sfx). --fix-sfx 에 필요")
    a = ap.parse_args()
    if a.fix_sfx:
        if not (a.sfx_dir and a.o):
            ap.error("--fix-sfx 는 --sfx-dir 와 -o <새 폴더> 가 필요합니다")
        dirs = [Path(d) for d in a.props]
        if len({d.name for d in dirs}) < len(dirs) or any((Path(a.o) / d.name).resolve() == d.resolve() for d in dirs):
            ap.error("구간 폴더 이름이 겹치거나 -o 가 원본 폴더입니다")
        secs = [tuple(json.loads((d / f).read_text(encoding="utf-8")) for f in ("props.json", "audio.json")) for d in dirs]
        sys.stderr.reconfigure(encoding="utf-8")
        memo = {}

        def shape(n):
            if n not in memo:
                f = Path(a.sfx_dir) / f"{n}.wav"
                if f.exists():
                    pcm = load_sfx(f); memo[n] = (crest_from(pcm), onset_from(pcm))
                else:
                    memo[n] = None; print(f"효과음 파일 없음: {f} → 시각·크기는 그대로", file=sys.stderr)
            return memo[n]
        print("\n".join(fix_sfx(secs, shape)) or "고칠 곳 없음", file=sys.stderr)
        for d, (_, audio) in zip(dirs, secs):
            (Path(a.o) / d.name).mkdir(parents=True, exist_ok=True)
            (Path(a.o) / d.name / "audio.json").write_text(json.dumps(audio, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    if len(a.props) > 1:
        ap.error("props.json 은 하나만 (구간 여러 개는 --fix-sfx 에서만)")
    props = json.loads(Path(a.props[0]).read_text(encoding="utf-8"))
    if a.fix_cuts:
        fixed, notes = fix_cuts(props)
        sys.stderr.reconfigure(encoding="utf-8"); print("\n".join(notes) or "고칠 곳 없음", file=sys.stderr)
        out = json.dumps(fixed, ensure_ascii=False, indent=1)
        if a.o:
            Path(a.o).write_text(out, encoding="utf-8")
        else:
            sys.stdout.reconfigure(encoding="utf-8"); print(out)
        return
    words = json.loads(Path(a.words).read_text(encoding="utf-8")) if a.words else None
    qs = [l.strip() for l in Path(a.questions).read_text(encoding="utf-8").splitlines() if l.strip()] if a.questions else None
    r = plan(props, words, a.offset, qs, a.hook)
    if a.audio:
        refine_onsets([x["event"] for x in r["auto"] + r["review"]], *load_audio(a.audio), a.audio_offset, words, a.offset)
    out = json.dumps(r, ensure_ascii=False, indent=1)
    if a.o:
        Path(a.o).write_text(out, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8"); print(out)


if __name__ == "__main__":
    main()
