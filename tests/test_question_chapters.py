"""질문 챕터 자막(TY-002) 테스트: 합성 구간 정답 + 김작가 TV 실측 질문 자막 7개 벤치마크(파일 있을 때). 실행: python tests/test_question_chapters.py"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
import question_chapters as q

seg = lambda t0, t1, text: {"t0": t0, "t1": t1, "text": text}
segs = [
    seg(0, 3, "안녕하세요 오늘 모신 분은 황 대표님입니다."),
    seg(10, 14, "자 그러면 대표님은 부자가 되는 사람들의 특징이 뭐라고 보세요?"),  # 질문 → 잡아야 함
    seg(20, 24, "그럼 대표님 그건 어떻게 하셨어요?"),  # 앞 질문 10초 뒤 후속 질문 → 버림
    seg(30, 31, "그럼 뭐예요 님?"),  # 2초 미만 맞장구 → 버림
    seg(70, 74, "그럼 대표님 요즘은 어떤 재테크를 하세요?"),  # 질문 → 잡아야 함
    seg(80, 84, "저는 그냥 예금만 했어요."),
]
c = q.cues(q.detect(segs))
assert [x["speech_t0"] for x in c] == [10, 70], c
assert c[0]["t0"] == 10.85 and c[0]["t1"] == round(10.85 + q.DUR_S, 2), c[0]
assert c[0]["text"] == "Q. 대표님은 부자가 되는 사람들의 특징이 뭐라고 보세요?", c[0]["text"]
close = q.cues([seg(10, 14, "a"), seg(13, 16, "b")])
assert close[0]["t1"] == round(13 + q.ONSET_S - q.GAP_BEFORE_NEXT_S, 2), close  # 다음 큐와 겹치지 않음
print("question_chapters synthetic ok")

# 실측 벤치마크: 김작가 TV 5iV7NuZBBoA, subs.py 로 측정한 질문 자막 등장 시각(1줄, 글자 아래끝 y≈965~985)
words = ROOT.parent / "lab-work" / "5iV7NuZBBoA" / "words.json"
if words.exists():
    gt = [21.83, 699.83, 1007.33, 1280.83, 1394.5, 1580.5, 1639.0]
    c = q.cues(q.detect(json.loads(words.read_text(encoding="utf-8"))["segments"]))
    hit = [g for g in gt if any(abs(x["t0"] - g) <= 5 for x in c)]
    tp = [x for x in c if any(abs(x["t0"] - g) <= 5 for g in gt)]
    print(f"kimjakga recall {len(hit)}/{len(gt)} precision {len(tp)}/{len(c)} (±5s)")
    assert len(hit) >= 6 and len(tp) >= 6, "기준선(2026-12-04: 6/7, 6/7)보다 나빠짐"
else:
    print("SKIP 실측 벤치마크 (words.json 없음)")
