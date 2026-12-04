"""T0017 자막 유형 분류 (측정값 기반 휴리스틱, 임계값은 가설).
python research/scripts/t17_caption_type.py <영상ID>...
입력: ../lab-work/<ID>/subs.json(자막 구간), words.json(발화 구간). OCR 문구는 보지 않고 '시간 관계'만 본다.
 - speech_cov : 발화 시간 중 자막이 떠 있는 비율     (대사형이면 높다)
 - cap_on_speech: 자막 시간 중 발화와 겹치는 비율    (대사형이면 높다, 질문 카드는 무음 위에 뜨므로 낮다)
 - orphan/min : 발화 없는 곳에 ≥1.5s 떠 있는 자막/분 (질문·제목 카드 후보)
분류(가설): speech_cov>=0.7 & cap_on_speech>=0.85 → 대사형 / speech_cov<0.35 → 질문형 / 그 외 혼합
"""
import json, sys
from pathlib import Path

W = Path(__file__).resolve().parents[2].parent / "lab-work"


def ov(a, b):
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def run(v):
    s = json.load(open(W / v / "subs.json", encoding="utf8"))
    w = json.load(open(W / v / "words.json", encoding="utf8"))
    caps = [(x["t0"], x["t1"]) for x in s["segments"]]
    # 단어 간격 0.4s 이하면 같은 발화로 이어 붙인다
    sp = []
    for g in w["segments"]:
        for x in g["words"]:
            if sp and x["t0"] - sp[-1][1] <= 0.4:
                sp[-1][1] = x["t1"]
            else:
                sp.append([x["t0"], x["t1"]])
    sp_t = sum(b - a for a, b in sp)
    cap_t = sum(b - a for a, b in caps)
    sp_cov = sum(ov(c, p) for c in caps for p in sp)  # 자막끼리 겹치지 않는다고 가정
    dur = max(sp[-1][1], caps[-1][1]) if caps else 0
    orphan = sum(1 for c in caps if c[1] - c[0] >= 1.5 and sum(ov(c, p) for p in sp) / (c[1] - c[0]) < 0.2)
    r = dict(id=v, dur_min=round(dur / 60, 1), caps_per_min=round(len(caps) / dur * 60, 1),
             speech_cov=round(sp_cov / sp_t, 2), cap_on_speech=round(sp_cov / cap_t, 2),
             orphan_per_min=round(orphan / dur * 60, 2))
    r["type"] = ("대사형" if r["speech_cov"] >= 0.7 and r["cap_on_speech"] >= 0.85
                 else "질문형" if r["speech_cov"] < 0.35 else "혼합")
    return r


if __name__ == "__main__":
    for v in sys.argv[1:]:
        print(json.dumps(run(v), ensure_ascii=False))
