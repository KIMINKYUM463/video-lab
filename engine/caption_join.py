"""자막 문구 결합 v0.1 (T0027): 시각·위치는 subs.py 측정 구간, 문구는 Gemini 가 읽은 글자.
Gemini 시각은 자주 틀리므로(5iV7: 699/709/1139 뒤섞임) 짝짓기는 '자막 문구 ↔ 그 구간 근처 발화 전사(words.json)'
글자 2-gram 포함률로 하고, Gemini 시각은 가까울 때만 작은 가산점으로 쓴다. 1:1 탐욕 배정.
사용: python engine/caption_join.py <lab-work/영상ID 폴더> [--type 질문]  → caption_timeline.json
"""
import json, re, sys
from pathlib import Path

PRE_S, POST_S = 15.0, 3.0   # 자막 등장 전 15s ~ 후 3s 발화를 비교 (질문은 말한 뒤 자막이 뜬다)
NEAR_S, NEAR_BONUS = 10.0, 0.3
MIN_SCORE = 0.35


def grams(s):
    s = re.sub(r"^Q\.\s*|[^\w]", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def speech_near(speech, t0):
    return " ".join(x["text"] for x in speech if x["t1"] > t0 - PRE_S and x["t0"] < t0 + POST_S)


def join(subs, captions, speech):
    caps, seen = [], set()
    for c in captions:  # 같은 문구 중복(Gemini 가 두 번 적음)은 하나로
        if c["text"] not in seen:
            seen.add(c["text"]); caps.append(c)
    pairs = []
    for ci, c in enumerate(caps):
        g = grams(c["text"])
        for si, s in enumerate(subs):
            score = len(g & grams(speech_near(speech, s["t0"]))) / max(len(g), 1)
            if abs(c.get("t", -1e9) - s["t0"]) <= NEAR_S:
                score += NEAR_BONUS
            if score >= MIN_SCORE:
                pairs.append((score, ci, si))
    used_c, used_s, out = set(), set(), []
    for score, ci, si in sorted(pairs, reverse=True):
        if ci in used_c or si in used_s:
            continue
        used_c.add(ci); used_s.add(si)
        s = subs[si]
        out.append({"t0": round(s["t0"], 2), "t1": round(s["t1"], 2), "box": [s["x0"], s["y0"], s["x1"], s["y1"]],
                    "text": caps[ci]["text"], "score": round(score, 2), "gemini_t": caps[ci].get("t")})
    return sorted(out, key=lambda x: x["t0"]), [c["text"] for i, c in enumerate(caps) if i not in used_c]


def main():
    d = Path(sys.argv[1])
    typ = sys.argv[sys.argv.index("--type") + 1] if "--type" in sys.argv else "질문"
    subs = json.loads((d / "subs.json").read_text(encoding="utf-8"))["segments"]
    gem = json.loads((d / "gemini.json").read_text(encoding="utf-8"))["result"]["captions"]["special_captions"]
    speech = json.loads((d / "words.json").read_text(encoding="utf-8"))["segments"]
    tl, unmatched = join(subs, [c for c in gem if c.get("type") == typ], speech)
    res = {"rule": "caption_join v0.1", "type": typ, "timeline": tl, "unmatched_gemini": unmatched}
    (d / "caption_timeline.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
