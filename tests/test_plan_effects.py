"""plan_effects 규칙 확인 (합성 자막, 렌더·네트워크 안 씀). 실행: python tests/test_plan_effects.py"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from plan_effects import plan, money_value, MONEY, PANELS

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
print("plan_effects ok")
