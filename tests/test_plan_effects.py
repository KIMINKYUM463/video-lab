"""plan_effects 규칙 확인 (합성 자막, 렌더·네트워크 안 씀). 실행: python tests/test_plan_effects.py"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from plan_effects import short_gaps, fix_gaps, crest_from, sfx_gain, plan, money_value, MONEY, PANELS, refine_onsets

S = lambda t0, t1, text: {"t0": t0, "t1": t1, "text": text}
all_text = lambda subs: " ".join(s["text"] for s in subs)

# 1) 체크리스트 체크 시각 = words 의 단어 시각, 항목 글은 자막을 잘라 쓴 것
subs = [S(0, 2, "안녕하세요 저는 김철수라고 합니다"), S(2.5, 5, "저는 매일 영상 소스 찾고"), S(5, 7.5, "대본 쓰고 음성 만들고"), S(7.5, 10, "편집까지 합니다")]
words = {"segments": [{"words": [{"w": w, "t0": t} for w, t in
         [("영상", 3.4), ("소스", 3.9), ("찾고", 4.3), ("대본", 5.2), ("쓰고", 5.9), ("음성", 6.4), ("만들고", 6.9)]]}]}
r = plan({"subs": subs, "cams": [{"t": 0}, {"t": 9.0}]}, words)
ck = [e for e in r["events"] if e["type"] == "checklist"]
assert ck, r
assert [i["t"] for i in ck[0]["items"]] == [3.4, 5.2, 6.4], ck
assert all(i["text"] in all_text(subs) for i in ck[0]["items"]), ck
assert ck[0]["t1"] < 9.0, "체크리스트는 다음 컷 전에 끝나야 한다"
assert any(e["type"] == "namecard" and e["name"] == "김철수" for e in r["events"]), r["events"]

# 2) 새 숫자 금지: 화면에 나가는 모든 숫자·금액이 자막 원문에 있다
subs = [S(0, 3, "처음에는 100만원,"), S(3, 5, "200만원 벌었다가"), S(5, 8, "월 천만원 정도 수익을 내고 있습니다"),
        S(10, 13, "예전에 2~3시간 걸릴 일을"), S(13, 16, "요즘은 5분만에 끝납니다")]
r = plan({"subs": subs})
src = all_text(subs).replace(" ", "")
for e in r["events"] + [x["event"] for x in r["review"]]:
    shown = json.dumps({k: v for k, v in e.items() if k not in ("t0", "t1", "t", "tw", "top", "d", "zoom", "n")}, ensure_ascii=False)
    for m in MONEY.findall(shown) + re.findall(r"\d[\d,~]*\s*(?:시간|분)", shown):
        assert m.replace(" ", "") in src, (m, e)
tb = [e for e in r["events"] if e["type"] == "table"]
assert tb and [row["cells"][1] for row in tb[0]["rows"]] == ["100만원", "200만원", "천만원"], tb
assert tb[0]["rows"][2].get("hi"), "가장 큰 금액 강조"
assert money_value("천만원") == 1e7 and money_value("100만원") == 1e6 and money_value("1,000만 원") == 1e7

# 3) 밀도: 1분 안 나열 6번 → 패널은 겹치지 않고 최대 3개, 나머지는 review
subs = [S(i * 9, i * 9 + 3, f"사과, 배, 감, 귤{i}") for i in range(6)]
r = plan({"subs": subs})
p = [e for e in r["events"] if e["type"] in PANELS]
assert len(p) <= 3, p
assert all(not (a["t0"] < b["t1"] and b["t0"] < a["t1"]) for a in p for b in p if a is not b), p
assert any(x["skip"] in ("겹침", "밀도 초과") for x in r["review"]), r["review"]

# 4) 카드 쌓기 글은 바꿔 쓰지 않고 잘라 쓰기만
subs = [S(0, 3, "한 달 두 달 하는 게 아니라 저는 3년을 했습니다"), S(10, 13, "돈이 압도적으로 크더라고요")]
r = plan({"subs": subs})
st = [x["event"] for x in r["auto"] + r["review"] if x["event"]["type"] == "stack"]
assert st and [i["text"] for i in st[0]["items"]] == ["저는 3년을 했습니다", "돈이 압도적으로 크더라고요"], st
# 5) batch4 구간 효과: 질문 2개 이상 → qbar, 금액 효과 → disclaimer, 이름 카드 → logoSub(빈 칸 채우기)
subs = [S(0, 2, "안녕하세요 저는 김철수라고 합니다"), S(10, 13, "처음에는 100만원,"), S(13, 15, "200만원 벌었다가"), S(15, 18, "월 천만원 정도 수익을 내고 있습니다")]
r = plan({"subs": subs, "events": [{"type": "question", "t0": 3, "t1": 5, "n": 1, "text": "a"}, {"type": "question", "t0": 6, "t1": 9, "n": 2, "text": "b"}]})
pp = {x["key"]: x for x in r["props"]}
assert pp["qbar"]["value"] is True and pp["disclaimer"]["value"] is True, pp
assert pp["logoSub"]["fill"] == ["logoSub"] and "김철수" in pp["logoSub"]["value"], pp
r = plan({"subs": [S(0, 3, "사과, 배, 감, 귤")]})  # 질문·금액·이름 없음 → 아무것도 안 켠다
assert r["props"] == [], r["props"]
# 6) 말소리 시작 보정: STT 단어 "나"(1.0~2.4)에 앞 무음이 붙어 실제 말은 1.6초부터 → 1.6으로.
#    "가"(0.2~1.2)는 짧은 단어 뒤 쉼이라 단어 구간 밖 무음 → 그대로. "다"는 무음 없음 → 그대로. 단어 끝을 모르면(stepbar 2.5) 그대로
import numpy as np
sr = 16000
tt = np.arange(int(sr * 4)) / sr
voice = 0.3 * np.sin(2 * np.pi * 220 * tt)
audio = np.where(((tt >= 0.2) & (tt < 1.2)) | ((tt >= 1.6) & (tt < 2.4)) | (tt >= 2.5), voice, 0.003 * np.sin(2 * np.pi * 50 * tt)).astype(np.float32)
ev = [{"type": "checklist", "t0": 0.2, "t1": 3.5, "items": [{"text": "가", "t": 0.2}, {"text": "나", "t": 1.0}, {"text": "다", "t": 2.5}]},
      {"type": "stepbar", "t0": 0, "t1": 3.5, "steps": [{"text": "a", "t": 1.0}]}]
ev[1]["steps"].append({"text": "b", "t": 2.5})
wd = {"segments": [{"words": [{"w": "가", "t0": 0.2, "t1": 1.2}, {"w": "나", "t0": 1.0, "t1": 2.4}, {"w": "다", "t0": 2.5, "t1": 3.5}]}]}
refine_onsets(ev, audio, sr, words=wd)
assert [i["t"] for i in ev[0]["items"]] == [0.2, 1.6, 2.5], ev[0]["items"]
assert abs(ev[1]["steps"][0]["t"] - 1.6) <= 0.01 and ev[1]["steps"][1]["t"] == 2.5, ev[1]
ev = [{"type": "checklist", "items": [{"text": "나", "t": 1.0}]}]
assert refine_onsets(ev, audio, sr)[0]["items"][0]["t"] == 1.0, "단어 끝을 모르면 옮기지 않는다"
# 7) 짧은 샷 없애기 (T0072, 7편 Q2 실제 값): 카드 끝 10.92 복귀 컷 + 0.12초 뒤 첫 문장 컷 → 카드가 덮인 8.72 에 한 번.
#    카드 클립은 늦게 시작하고 앞 클립이 늘어난다(원본 시각 맞물림 유지). 카드 밖 0.2초 간격 컷 두 개는 하나로.
from plan_effects import fix_cuts
cm = lambda t, s, d=0: {"t": t, "s": s, "x": 990, "y": 230, "d": d}
pr = {"events": [{"type": "question", "t0": 8.02, "t1": 10.92}],
      "clips": [{"src": "a", "srcStart": 0.0, "start": 4.18, "dur": 3.84}, {"src": "a", "srcStart": 0.94, "start": 8.02, "dur": 2.9},
                {"src": "a", "srcStart": 3.84, "start": 10.92, "dur": 26.34}],
      "cams": [cm(4.18, 1.2), cm(8.02, 1.0), cm(10.92, 1.42), cm(11.04, 1.2), cm(14.66, 1.42), cm(31.42, 1.42, 0.45), cm(71.34, 1.2), cm(71.54, 1.0)]}
fx, notes = fix_cuts(pr)
assert [(c["t"], c["s"]) for c in fx["cams"]] == [(4.18, 1.2), (8.72, 1.2), (14.66, 1.42), (31.42, 1.42), (71.34, 1.0)], fx["cams"]
cl = fx["clips"]
assert (cl[0]["dur"], cl[1]["start"], cl[1]["srcStart"], cl[1]["dur"]) == (4.54, 8.72, 1.64, 2.2), cl
assert all(abs(c["srcStart"] - c["start"] - (o["srcStart"] - o["start"])) < 1e-6 for c, o in zip(cl, pr["clips"])), "원본 시각 어긋남"
assert pr["cams"][2]["t"] == 10.92, "원본 props 는 그대로"
ts = [c["t"] for c in fx["cams"] if c["d"] == 0]
assert all(b - a >= 0.4 for a, b in zip(ts, ts[1:])), ts
# 8) 카드 사이 1.5초 (T0073, W3 QC v3 실제 값): 맞닿은 카드(간격 0)도 잡는다. 앞 카드 끝 당기기 / 질문 카드 뒤로 옮기기 / 뺌
Q = lambda t0, t1: {"type": "question", "t0": t0, "t1": t1}
assert short_gaps([Q(0, 4.18), {"type": "namecard", "t0": 4.18, "t1": 8.02}]) == [(4.18, 0.0)], "맞닿은 카드(간격 0) 못 잡음"
ev = [Q(0, 4.18), {"type": "namecard", "t0": 4.18, "t1": 8.02}, Q(8.02, 10.92), {"type": "compare", "t0": 31.62, "t1": 37.26, "tw": 33.82}, Q(37.26, 42.48)]
fix_gaps(ev)
nc, cp = ev[1], ev[3]
assert (nc["t0"], round(nc["t1"] - nc["t0"], 2)) == (12.46, 3.84) and cp["t1"] == 35.72, (nc, cp)
assert short_gaps(ev) == [], short_gaps(ev)
assert [(e["t0"], e["t1"]) for e in ev if e["type"] == "question"] == [(0, 4.18), (8.02, 10.92), (37.26, 42.48)], "질문 카드는 고정"
ev = [{"type": "bigtype", "t0": 2.73, "t1": 6.41}, {"type": "title", "t0": 6.61, "t1": 9}]
fix_gaps(ev); assert [e["type"] for e in ev] == ["bigtype"], "덜 값진 title 을 뺀다"
# 9) 효과음 크기: 같은 -10 dB 목표라도 crest 가 낮은 소리(단계 바)는 가정 9dB 식보다 작게 → 실제 100ms RMS 가 목표에 닿는다
sr, tt = 48000, np.arange(48000) / 48000
sine = np.stack([0.5 * np.sin(2 * np.pi * 440 * tt)] * 2, 1)  # 정현파 crest = 3.01 dB
spike = np.zeros((sr, 2)); spike[:2400] = 0.5 * np.random.default_rng(0).standard_normal((2400, 1)).clip(-1, 1); spike[100] = 1.0  # 짧은 소리 crest 큼
cs, cx = crest_from(sine), crest_from(spike)
assert abs(cs - 3.01) < 0.05 and cx > cs + 3, (cs, cx)
assert sfx_gain(-10, 9.0) == round(10 ** (-13 / 20) / 0.75, 3), "crest=9 면 level-k 환산(기존 W3 식)"
assert sfx_gain(-10, cs) < sfx_gain(-10, cx)
for lv in (-8, -10, -12):  # 식 역산: 20log(v*0.75) = level + crest - 9 - k
    for c in (cs, cx, 11.8, 4.2):
        v = sfx_gain(lv, c)
        assert abs(20 * np.log10(v * 0.75) - (lv + c - 9 - 3.0)) < 0.05, (lv, c, v)
# 10) 효과음 정리 (2026-12-16, 7편 v5 실제 값): 늦게 들리는 패널 당김, 컷 휙 연속 제거, 큰 소리 줄임, 질문 카드는 같은 소리 유지
from plan_effects import fix_sfx, onset_from
SH = {"earshot/panel": (11.8, 0.245), "earshot/cut": (12.59, 0.125), "earshot/chapter": (8.41, 0.226), "earshot/money": (9.7, 0.003), "earshot/name": (9.0, 0.147)}
X = lambda t, n, v=0.22: {"t": t, "n": n, "v": v}
secs = [({"style": "hook", "dur": 8.917, "events": [{"type": "bigtype", "t0": 2.73, "t1": 6.41}]}, {"clips": [1], "sfx": [X(0.0, "whoosh_big", 0.5), X(2.74, "earshot/money", 0.322)], "bgm": []}),
        ({"style": "intro", "dur": 229.072, "cams": [{"t": t} for t in (14.66, 18.7, 23.5, 27.94)],
          "events": [Q(0.0, 4.42), Q(8.02, 10.92), {"type": "namecard", "t0": 60.0, "t1": 63}]},
         {"clips": [], "sfx": [X(0.0, "earshot/panel"), X(7.94, "earshot/panel"), X(14.58, "earshot/cut"), X(18.62, "earshot/cut"), X(23.42, "earshot/cut"), X(27.86, "earshot/cut"),
                               X(60.0, "pop"), X(60.0, "earshot/name"), X(100.0, "모르는소리", 0.9)], "bgm": []})]
notes = fix_sfx(secs, SH.get)
h, i = secs[0][1]["sfx"], secs[1][1]["sfx"]
assert [(x["t"], x["n"]) for x in h] == [(0.0, "whoosh_big"), (2.74, "earshot/money")], h
assert h[0]["v"] == sfx_gain(-8, 8.41) and h[1]["v"] == 0.322, h  # 옛 이름도 실제 나가는 파일(chapter)로 잰다
assert [(x["t"], x["n"]) for x in i] == [(-0.245, "earshot/panel"), (7.775, "earshot/panel"), (14.58, "earshot/cut"), (27.86, "earshot/cut"), (59.853, "pop"), (100.0, "모르는소리")], i
assert i[-1]["v"] == 0.9, "파일이 없는 소리는 크기·시각 그대로"
assert secs[0][1]["clips"] == [1] and set(i[0]) == {"t", "n", "v"}, "audio.json 형식 그대로"
assert fix_sfx(secs, SH.get) == [], "두 번 돌려도 그대로"
first = [({"dur": 5, "events": [Q(0.0, 3)]}, {"sfx": [X(0.0, "earshot/panel")]})]
fix_sfx(first, SH.get); assert first[0][1]["sfx"][0]["t"] == 0, "영상 시작보다 앞으로는 못 간다"
busy = [({"style": "hook", "dur": 60, "events": [{"type": "emoji", "t0": t, "t1": t + 1} for t in (1, 3, 7)] + [{"type": "bigtype", "t0": 5, "t1": 6}]},
         {"sfx": [X(1, "a"), X(3, "b"), X(5, "c"), X(7, "d")]})]
fix_sfx(busy, SH.get); assert [x["n"] for x in busy[0][1]["sfx"]] == ["a", "b", "c"], "10초에 3개까지, 거대 글씨는 남긴다"
assert abs(onset_from(np.concatenate([np.zeros((4800, 2)), np.ones((4800, 2))])) - 0.105) < 0.001
# 11) 단어 안의 쉼 (2026-12-16, 7편에서 쉼 앞뒤를 따로 인식시켜 확인한 실제 시각으로 만든 소리). 단어 시작 = 2.0초
def spoken(tail, onset, end, e=None):
    """2.0초 앞은 앞말, 단어는 2.0~2.0+end. 소리: 2.0+tail 까지, 쉼, 2.0+onset 부터 다시 → 옮긴 만큼(초)"""
    on = (tt16 < 2.0 + tail) | (tt16 >= 2.0 + onset)
    e = e or {"type": "stepbar", "steps": [{"t": 2.0}]}
    refine_onsets([e], np.where(on, 0.3, 0.003) * np.sin(2 * np.pi * 220 * tt16), 16000, words={"segments": [{"words": [{"w": "x", "t0": 2.0, "t1": 2.0 + end}]}]})
    return round((e["steps"][0]["t"] if "steps" in e else e["rows"][0]["t"] if "rows" in e else e["t0"]) - 2.0, 2)
tt16 = np.arange(16000 * 5) / 16000
for name, tail, onset, end in (("편집까지", .24, .62, 1.06), ("링크에", .27, .63, 1.02), ("월", .20, .49, .60), ("저한테", .26, .52, .62), ("이 영상", .21, .60, .58), ("고퀄리티", .39, .74, 1.22)):
    assert abs(spoken(tail, onset, end) - onset) <= 0.02, (name, "앞말 꼬리 뒤 실제 말로 옮겨야 한다", spoken(tail, onset, end))
for name, tail, onset, end in (("신청 / 하시고", .50, .88, 1.20), ("됩니다 / 저는", .18, .36, .18), ("많았습니다", .34, .51, .48), ("있다 / 라고", .38, .58, .60)):
    assert spoken(tail, onset, end) == 0, (name, "그 단어를 말하고 쉰 것은 그대로")
assert abs(spoken(.2, .49, .6, {"type": "table", "rows": [{"cells": ["", "월 천만원"], "t": 2.0}]}) - .49) <= .02 and abs(spoken(.2, .49, .6, {"type": "bigtype", "t0": 2.0, "t1": 4}) - .49) <= .02, "표 줄·거대 글씨도"
assert spoken(.2, .49, .6, {"type": "stepbar", "steps": [{"t": 2.3}]}) == 0.3, "단어 시작이 아닌(손으로 맞춘) 시각은 그대로"
# 4차 효과(12-29): loop·pile = 옆 패널, rank·toolmap = 화면 전체, level = 왼쪽 위 (각 .tsx 의 겹침 검사와 같은 쪽)
from plan_effects import clashes
E = lambda ty, **k: {"type": ty, "t0": 0, "t1": 5, **k}
for a, b in (("loop", "pile"), ("loop", "checklist"), ("pile", "growth"), ("rank", "checklist"), ("toolmap", "pricetag"), ("rank", "toolmap"), ("loop", "rank"),
             ("level", "brand"), ("level", "title"), ("level", "level"), ("level", "checklist"), ("level", "rank"), ("level", "loop")):
    assert clashes(E(a), E(b)) and clashes(E(b), E(a)), (a, b)
for a, b in (("level", "namecard"), ("level", "question"), ("loop", "brand"), ("rank", "namecard"), ("checklist", "brand")):
    assert not clashes(E(a), E(b)) and not clashes(E(b), E(a)), (a, b)
assert not clashes(E("level"), E("pip")) and clashes(E("level"), E("pip", side="left")), "level 은 오른쪽 pip 과만 같이"
# 5차 효과(12-29): income = 옆 패널, tier = 화면 전체 (Income.tsx SIDE_BUSY·Tier.tsx 와 같은 쪽)
for a, b in (("income", "pile"), ("income", "loop"), ("income", "checklist"), ("income", "income"), ("tier", "rank"), ("tier", "checklist"), ("tier", "income"), ("tier", "tier"), ("level", "income"), ("level", "tier")):
    assert clashes(E(a), E(b)) and clashes(E(b), E(a)), (a, b)
assert not clashes(E("income"), E("namecard")) and not clashes(E("namecard"), E("income")), "income 은 아래 이름 카드와 같이 (SIDE_BUSY 에 없음)"
# 6차 효과(12-29): slide = 화면 전체(질문 바·고지·가림·xfade 만 같이), facecam left = 왼쪽 효과·income 금지, big = 화면 가리키는 효과 금지 (Slide.tsx OK·Face.tsx faceCheck 와 같은 쪽)
FL, FB = (lambda **k: E("facecam", mode="left", **k)), (lambda **k: E("facecam", mode="big", **k))
for a, b in ((E("slide"), E("checklist")), (E("slide"), E("rank")), (E("slide"), E("namecard")), (E("slide"), E("question")), (E("slide"), E("level")), (E("slide"), E("slide")),
             (FL(), E("pip", side="left")), (FL(), E("checklist", side="left")), (FL(), E("income")), (FL(), FB()), (FB(), E("callout")), (FB(), E("lens")), (FB(), E("pip")), (FB(), E("pick"))):
    assert clashes(a, b) and clashes(b, a), (a, b)
for a, b in ((E("slide"), E("qbar")), (E("slide"), E("disclaimer")), (E("slide"), E("redact")), (E("slide"), E("xfade")),
             (FL(), E("pip")), (FL(), E("checklist", side="right")), (FL(), E("callout")), (FB(), E("income")), (FB(), E("checklist", side="left")), (FL(), E("level"))):
    assert not clashes(a, b) and not clashes(b, a), (a, b)
# 7차 효과(12-29): notify = 화면 전체(질문 바·고지·가림·xfade·facecam left 만 같이), msg = Msg.tsx MSG_BUSY, frame = Frame.tsx FRAME_BUSY (5f9a7ef 부터 가림은 같이 써도 됨)
for a, b in ((E("notify"), E("checklist")), (E("notify"), E("namecard")), (E("notify"), E("question")), (E("notify"), E("level")), (E("notify"), E("msg")), (E("notify"), E("notify")),
             (E("notify"), FB()), (E("notify"), E("slide")), (E("notify"), E("frame")),
             (E("msg"), E("checklist")), (E("msg"), E("burst")), (E("msg"), E("pip")), (E("msg"), E("msg")), (E("msg"), E("frame")), (E("msg"), E("income")), (E("msg", side="left"), FL()),
             (E("frame"), E("callout")), (E("frame"), E("lens")), (E("frame"), E("factcheck")), (E("frame"), E("burst")), (E("frame"), E("frame")), (E("frame"), E("teaser")), (E("frame"), E("rank"))):
    assert clashes(a, b) and clashes(b, a), (a, b)
for a, b in ((E("notify"), E("qbar")), (E("notify"), E("disclaimer")), (E("notify"), E("redact")), (E("notify"), E("xfade")), (E("notify"), FL()),
             (E("msg"), E("qbar")), (E("msg"), E("redact")), (E("msg"), E("callout")), (E("msg"), E("lens")), (E("msg"), E("factcheck")), (E("msg"), E("level")), (E("msg"), FB()), (E("msg"), FL()), (E("msg", side="left"), FB()),
             (E("frame"), E("qbar")), (E("frame"), E("disclaimer")), (E("frame"), E("redact")), (E("frame"), E("checklist")), (E("frame"), E("income")), (E("frame"), E("level")), (E("frame"), E("namecard")), (E("frame"), FL()), (E("frame"), FB())):
    assert not clashes(a, b) and not clashes(b, a), (a, b)
# 8차 효과(12-30): wipe = Wipe.tsx WIPE_BUSY(t∓0.25), laugh = Laugh.tsx LAUGH_BUSY(옆 패널·화면 덮는 효과·왼쪽 위·말풍선), preview = Preview.tsx PREVIEW_BUSY(왼쪽 위만) + quad·rank·tier·toolmap·slide·notify 는 상대 쪽이 멈춤
from plan_effects import wipe_span, sfx_anchors
W = lambda: wipe_span({"type": "wipe", "t": 2.5})
assert (W()["t0"], W()["t1"]) == (2.25, 2.75) and wipe_span(E("checklist")) == E("checklist")
for a, b in ((W(), E("chapter")), (W(), E("bumper")), (W(), E("titlecard")), (W(), E("flash")), (W(), W()), (W(), E("slide")), (W(), E("notify")), (W(), E("rank")), (W(), E("quad")),
             (E("laugh"), E("checklist")), (E("laugh"), E("burst")), (E("laugh"), E("msg")), (E("laugh"), E("level")), (E("laugh"), E("title")), (E("laugh"), E("preview")), (E("laugh"), E("laugh")),
             (E("laugh"), E("pip")), (E("laugh"), E("frame")), (E("laugh"), E("teaser")), (E("laugh"), E("income")), (E("laugh"), E("tier")),
             (E("preview"), E("level")), (E("preview"), E("title")), (E("preview"), E("badge")), (E("preview"), E("preview")), (E("preview"), E("pip", side="left")), (E("preview"), E("toolmap")), (E("preview"), E("slide"))):
    assert clashes(a, b) and clashes(b, a), (a, b)
for a, b in ((W(), E("question")), (W(), E("qbar")), (W(), E("checklist")), (W(), E("burst")), (W(), E("level")), (W(), E("frame")), (W(), E("msg")), (W(), E("redact")), (W(), FL()), (W(), FB()), (W(), E("laugh")), (W(), E("preview")),
             (E("laugh"), E("qbar")), (E("laugh"), E("disclaimer")), (E("laugh"), E("redact")), (E("laugh"), E("nametag")), (E("laugh"), E("namecard")), (E("laugh"), E("callout")), (E("laugh"), E("question")), (E("laugh"), FL()), (E("laugh"), FB()),
             (E("preview"), E("pip")), (E("preview"), E("checklist")), (E("preview"), E("bigtype")), (E("preview"), E("burst")), (E("preview"), E("qbar")), (E("preview"), E("namecard")), (E("preview"), E("brand")), (E("preview"), FL()), (E("preview"), FB())):
    assert not clashes(a, b) and not clashes(b, a), (a, b)
assert [a[:2] for a in sfx_anchors({"events": [{"type": "wipe", "t": 10.0}]})] == [(9.75, "wipe")], "wipe 소리 자리 = t−0.25 (t 만 있어도 안 멈춤)"
print("plan_effects ok")
