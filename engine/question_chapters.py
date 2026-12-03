"""질문 챕터 자막(TY-002): words.json(faster-whisper 구간) → 진행자 질문 후보 → 'Q. …' 자막 큐 JSON.

사용: python engine/question_chapters.py <words.json> [--out cues.json]
타이밍은 김작가 TV 실측(presets/captions/interview-question-chapter.json): 질문 발화 시작 +0.85s 등장, 중앙 5.8s 유지.
shortcut: 화자 분리 없이 문장 모양(호칭·전환어·의문사·의문 어미)만 본다. 1편(7개)으로 맞춘 규칙이라
          다른 채널 정답으로 재검증 전까지 '초안'이며, 문구는 군말만 지운 구어 — 문어체 압축은 사람/LLM 이 한다.
"""
import json, re, sys
from pathlib import Path

ONSET_S, DUR_S, MIN_GAP_S, MIN_SPEECH_S, GAP_BEFORE_NEXT_S = 0.85, 5.8, 45.0, 2.0, 0.2
OPENER = re.compile(r"^(자|그럼|그러면|그러면은|결국|혹시)\b")
ADDRESS = re.compile(r"\S님")  # 대표님·선생님 같은 호칭
WH = re.compile(r"뭐|무엇|어떤|어떻게|어디|왜|언제|얼마|누가|차이")
ASK_END = re.compile(r"(\?|까요|세요|나요|가요|인가요?|는지|다면|던데|신가요?|습니까|을까|ㄹ까)[.?!]?$")
FILLER = re.compile(r"\b(자|그럼|그러면|그러면은|좀|혹시|이제|근데|어|음|그)\s+")


def score(text):
    t = text.strip()
    return sum(bool(p.search(t)) for p in (OPENER, ADDRESS, WH, ASK_END))


def draft_text(text):
    t = FILLER.sub("", text.strip() + " ").strip().rstrip(".?!")
    return f"Q. {t}?"


def detect(segments, min_score=3):
    """질문 후보 구간. 앞 챕터와 MIN_GAP_S 안이면 버린다(후속 질문·맞장구 회피)."""
    out, last = [], -1e9
    for s in segments:
        if s["t1"] - s["t0"] < MIN_SPEECH_S or score(s["text"]) < min_score or s["t0"] - last < MIN_GAP_S:
            continue
        out.append(s)
        last = s["t0"]
    return out


def cues(questions):
    out = []
    for i, q in enumerate(questions):
        t0 = q["t0"] + ONSET_S
        t1 = t0 + DUR_S
        if i + 1 < len(questions):
            t1 = min(t1, questions[i + 1]["t0"] + ONSET_S - GAP_BEFORE_NEXT_S)
        out.append({"t0": round(t0, 2), "t1": round(t1, 2), "text": draft_text(q["text"]),
                    "speech_t0": q["t0"], "speech": q["text"], "score": score(q["text"])})
    return out


def main(argv):
    src = Path(argv[0])
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else src.with_name("question_chapters.json")
    segs = json.loads(src.read_text(encoding="utf-8"))["segments"]
    res = {"source": str(src), "rule": "TY-002 v0.1", "cues": cues(detect(segs))}
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(res['cues'])} cues -> {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
