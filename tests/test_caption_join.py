"""자막 문구 결합(T0027) 테스트: 합성(Gemini 시각이 뒤섞인 경우) + 김작가 5iV7NuZBBoA 벤치마크(파일 있을 때).
실행: python tests/test_caption_join.py"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
import caption_join as j

sub = lambda t0: {"t0": t0, "t1": t0 + 5, "x0": 0, "y0": 900, "x1": 1900, "y1": 970}
sp = lambda t0, text: {"t0": t0, "t1": t0 + 3, "text": text}
subs = [sub(100), sub(300), sub(500)]
speech = [sp(95, "그럼 요즘 어떤 재테크를 하세요"), sp(295, "처음 시작한 계기가 뭐였어요"), sp(495, "오늘 날씨 좋네요")]
caps = [{"t": 310, "text": "Q. 요즘 어떤 재테크를 하는가?"},   # Gemini 시각이 엉뚱한 구간(300) 근처
        {"t": 120, "text": "Q. 처음 시작한 계기는?"},
        {"t": 120, "text": "Q. 처음 시작한 계기는?"},          # 중복 → 하나로
        {"t": 500, "text": "Q. 은퇴 후 계획은?"}]              # 발화 없음 + 시각만 맞음 → 문턱 미달로 버림
tl, un = j.join(subs, caps, speech)
assert [(x["t0"], x["text"]) for x in tl] == [(100, caps[0]["text"]), (300, caps[1]["text"])], tl
assert un == ["Q. 은퇴 후 계획은?"], un
print("caption_join synthetic ok")

# 정답: subs.py 질문 자막 7개 시각 + 문구(2026-12-04 원본 프레임 눈 확인, lab-work/t27/stack.png)
GT = [(21.83, "직장인들이 월급만 모아서 절대 부자가 될 수 없는 이유는 무엇인가"),
      (699.83, "부자가 되는 기회를 잡는 사람들의 특징이 있는가"),
      (1007.33, "부자가 되기 위해서 없애야 하는 것은 하지 말아야 하는 것은"),
      (1280.83, "결국 부자가 되는 사람과 가난한 사람들의 차이점은 무엇인가"),
      (1394.5, "경제적 자유를 얻은 후 돈에 대한 가치와 인식은 어떻게 변했는가"),
      (1580.5, "지금 부자들은 어떤 재테크를 하고 있는가"),
      (1639.0, "2023년 돈은 어디로 이동하는가 부의 시그널은 무엇이 있는가")]
d = ROOT.parent / "lab-work" / "5iV7NuZBBoA"
if all((d / f).exists() for f in ("subs.json", "gemini.json", "words.json")):
    subs = json.loads((d / "subs.json").read_text(encoding="utf-8"))["segments"]
    gem = json.loads((d / "gemini.json").read_text(encoding="utf-8"))["result"]["captions"]["special_captions"]
    speech = json.loads((d / "words.json").read_text(encoding="utf-8"))["segments"]
    tl, _ = j.join(subs, [c for c in gem if c["type"] == "질문"], speech)
    def ok(x):  # 시각 ±0.5s + 문구 2-gram 겹침 ≥0.8 (Gemini 띄어쓰기·조사 차이 허용)
        return any(abs(x["t0"] - t) <= 0.5 and len(j.grams(x["text"]) & j.grams(g)) / len(j.grams(g)) >= 0.8 for t, g in GT)
    good = sum(map(ok, tl))
    print(f"kimjakga paired {good}/{len(GT)} correct, wrong {len(tl) - good}")
    assert good >= 6 and len(tl) == good, "기준선(2026-12-04: 6/7, 오답 0)보다 나빠짐"
else:
    print("SKIP 실측 벤치마크 (subs/gemini/words 없음)")
