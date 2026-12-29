"""qc6 손질 확인: python tests/test_qc6_head.py (cwd 상관없음)
1) T3 쉼 0.22초(원래 0.3 문턱에 걸려 ok) → T.  2) T3 stt 가로지름 단어의 시작이 p 뒤 0.05초(받아쓰기 어긋남) → T.
3) T3 덩어리 0.9초 → ok(한도 0.8 유지: 공개판 '다섯 단계예요.' 같은 0.9초 짧은 첫 문장 오탐 2곳).  4) 쉼 0.15초는 여전히 ok(단어 사이).  5) 홀로 선 '다'(부사) head 안 잡음, '됩니다' 는 잡음."""
import pathlib, sys
import numpy as np
LAB = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "analyze")); sys.path.insert(0, str(LAB / "tests"))
import cutaudit as ca, ghostqc as gq  # noqa: E402
from test_cutaudit import levels  # noqa: E402

W = [dict(w="고르시면", s=1.0, e=1.6), dict(w="됩니다", s=1.6, e=1.95), dict(w="2단계", s=2.65, e=3.2)]
# 1) 쉼 0.22초
h = ca.judge_head(ca.Src(levels([(.5, 2.2, 0), (2.2, 2.42, -28), (2.42, 3.6, 0)], 4.0), W), 1.5, .25)
assert h["mode"] == "T" and h["how"] == "말 가운데", h
# 2) 가로지름 단어 시작이 p 뒤(stt 가 소리보다 늦게 잡힘)
W2 = [dict(w="고르시면", s=1.3, e=1.6), dict(w="됩니다", s=1.6, e=1.95), dict(w="2단계", s=2.65, e=3.2)]
h = ca.judge_head(ca.Src(levels([(.5, 2.2, 0), (2.2, 2.9, -28), (2.9, 3.6, 0)], 4.0), W2), 1.5, .25)
assert h["mode"] == "T", h
# 3) 덩어리 0.9초 → ok
W3 = [dict(w="고르시면", s=1.0, e=1.8), dict(w="됩니다", s=1.8, e=2.15), dict(w="2단계", s=2.85, e=3.4)]
h = ca.judge_head(ca.Src(levels([(.5, 2.4, 0), (2.4, 3.1, -28), (3.1, 3.8, 0)], 4.2), W3), 1.5, .25)
assert h["sev"] == "ok", h
# 4) 쉼 0.15초 = 단어 사이 → ok
assert ca.judge_head(ca.Src(levels([(.5, 2.2, 0), (2.2, 2.35, -28), (2.35, 3.6, 0)], 4.0), W), 1.5, .25)["sev"] == "ok"


# 5) audit_head: 앞 클립 + 이 클립(p=2.0). 되살린 단어가 '다'(부사) 이면 안 잡고 '됩니다' 면 잡음
def ah(word):
    x = levels([(.5, 1.9, 0), (2.3, 3.5, 0)], 4.0)
    ws = [dict(w="그리고", s=1.2, e=1.6), dict(w=word, s=1.6, e=1.95), dict(w="오늘", s=2.3, e=2.7), dict(w="시작해요", s=2.7, e=3.3)]
    srcs = {"a": ca.Src(x, ws), "prev": ca.Src(np.zeros(1600, "float32"), [])}
    clips = [dict(sec="body", key="prev", src="prev", a=0.0, b=1.0, T=0.0), dict(sec="body", key="a", src="a", a=2.0, b=3.5, T=10.0)]
    subs = [dict(sec="body", T0=10.0, T1=11.5, text=f"{word} 오늘 시작해요")]
    return [r["word"] for r in gq.audit_head(clips, subs, srcs) if r["kind"] == "head"]
assert ah("됩니다") == ["됩니다"], ah("됩니다")
assert ah("다") == [], ah("다")
print("qc6 head ALL OK")
