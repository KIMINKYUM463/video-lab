"""subqc 합성 테스트: 원고(원본 박힌 자막 OCR)와 완성본 자막을 대조해
동음 오기(replace word), OCR 자모 오독 모양(ocr_like), 숫자 값 다름(num), 숫자 표기만 다름(num_fmt), 받아쓰기에 있는데 자막에서 빠진 말(missing),
자막에만 있는 말(extra)을 내고, 띄어쓰기·문장부호 차이, Windows OCR 의 'AI'->'시' 오독, 말에도 없는 원고 말(편집이 자름),
한 읽기에만 있는 OCR 오독은 내지 않는지 본다. --screen(장표·카드 낱말 대조)도 본다. 문장은 모두 지어낸 것(실제 영상 문구 아님)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analyze"))
import subqc


def mk(texts, dt=2.0):
    return [dict(i=i, t0=i * dt, t1=(i + 1) * dt, text=t, ocr_unstable=False) for i, t in enumerate(texts)]


def ref(text, subs):
    return dict(text=text, t0=0, t1=0, subs=set(subs))


def heard_of(words):
    return [dict(w=w, s=s, e=s + 0.3) for w, s in words]


def main():
    subs = mk(["바다 넘어 섬으로", "배를 타고 갑니다.", "하루만 2,300원이고 사흘 무료", "천자까지만 적으니까", "3월 새 규칙은", "AI 그림을 쓴 경우",
               "천천히 따라 하세요.", "하세요 다음은 순서입니다"])
    refs = [ref("바다 너머 섬으로 배를 타고 갑니다", [0, 1]), ref("하루 1만 2천3백 원이고, 사흘 무료", [2]), ref("1000자까지만 적으니까", [3]),
            ref("2023년 3월 새 규칙은", [4]), ref("시 그림을 쓴 경우", [5]), ref("천천히 따라 하세요", [6]), ref("다음은 순서입니다", [7])]
    heard = heard_of([("2023년", 8.0), ("3월", 8.4)])
    c = subqc.compare(subs, refs, heard)
    got = {(x["sub"], x["tag"], x["kind"]) for x in c}
    assert (0, "replace", "word") in got, c
    assert next(x for x in c if x["sub"] == 0)["fix"] == "바다 너머 섬으로", c
    assert (2, "replace", "num") in got, c
    assert next(x for x in c if x["sub"] == 2)["fix"] == "하루 1만 2천3백 원이고 사흘 무료", c
    assert (3, "replace", "num_fmt") in got, c
    assert (4, "missing", "num") in got, c
    assert next(x for x in c if x["sub"] == 4)["fix"] == "2023년 3월 새 규칙은", c   # 빠진 말은 끼워 넣고 앞뒤 어절은 자막 그대로
    assert (7, "extra", "word") in got, c
    for i in (1, 5, 6):   # 문장부호·띄어쓰기·AI/시 차이는 후보 아님
        assert not any(x["sub"] == i for x in c), (i, c)
    # 말에도 없는 원고 말은 편집이 자른 것: missing 아님
    c2 = subqc.compare(subs, refs, heard_of([("3월", 8.4)]))
    assert not any(x["tag"] == "missing" for x in c2), c2
    # 세 읽기 합의: 한 읽기에만 있는 오독은 버린다
    s3 = mk(["작은 컵을 고른다"])
    v = [subqc.compare(s3, [ref(t, [0])]) for t in ("작은 겁을 고른다", "작은 컵을 고른다", "작은 겁을 고른다")]
    keep, drop = subqc.consensus(v)
    assert keep == [] and drop == 1, (keep, v)
    v = [subqc.compare(s3, [ref("작은 컵을 고룬다", [0])]) for _ in range(3)]
    assert len(subqc.consensus(v)[0]) == 1
    # OCR 이 자주 내는 자모 한 개 오독(ㅋ/ㄱ, ㅗ/ㅓ)은 ocr_like 로 맨 뒤, 받아쓰기형 오기(ㄴ/ㄹ, 받침 ㄷ/ㄱ)는 word
    assert subqc.kind_of("컵을", "겁을") == "ocr_like" and subqc.kind_of("곳에", "것에") == "ocr_like"
    assert subqc.kind_of("날개", "랄개") == "word" and subqc.kind_of("묻어", "묵어") == "word"
    # OCR 줄 고르기: 한 행이 두 줄로 쪼개져 순서가 바뀌어도 왼쪽부터 잇고, 띠 위쪽 작은 장표 글자·왼쪽 정렬 각주는 뺀다
    d = dict(lines=[dict(text="를 차례로 담고", x0=796, x1=1293, y0=62, y1=122), dict(text="상자 세 개", x0=626, x1=793, y0=83, y1=128),
                    dict(text="장표 글자", x0=700, x1=900, y0=3, y1=32), dict(text="출처: 예시 자료", x0=60, x1=700, y0=130, y1=170)])
    assert subqc.ocr_text(d) == "상자 세 개 를 차례로 담고", subqc.ocr_text(d)
    assert subqc.num_values("1만 2천3백 원") == [12300] and subqc.num_values("하루만 2,300원") == [2300] and subqc.num_values("천자") == [1000]
    assert subqc.num_values("수십 개") == [] and subqc.num_values("2023년 3월") == [2023, 3] and subqc.num_values("세 개") == [3]
    # 화면 글자 대조(--screen): 근처 장표·카드 낱말과 자모 1~2개 다른 자막 어절. 조사만 다르거나 자막 표기도 화면에 있으면 아님,
    # 장표 한 장에만 있는 낱말(OCR 오독일 수 있음)은 사전에서 뺀다, 15초 창 밖은 안 본다
    s4 = [dict(i=0, t0=0, t1=2, text="파투너는 서울역으로 갑니다"), dict(i=1, t0=3, t1=4, text="가서 묻어 둔 상자가 계단"),
          dict(i=2, t0=100, t1=101, text="가서 묻어"), dict(i=3, t0=4, t1=5, text="사진 한 장")]
    fr = [(1, "공식 파트너 안내", "h30", "f1"), (3, "공식 파트너 안내", "h30", "f2"), (1, "부산역으로 가는 길", "h70", "f1"),
          (3, "부산역으로 가는 길", "h70", "f2"), (3, "묵어 둔 짐", "h48", "f2"), (60, "계단 오르기", "h40", "f9"), (3, "한 장만 본 사긴", "h30", "f2")]
    sc = subqc.screen_check(s4, fr, [(2, "묵어 둔 상자의 길"), (3, "계담 정리")])
    got = {(c["sub"], c["said"], c["ref"]) for c in sc}
    assert got == {(0, "파투너는", "파트너는"), (1, "묻어", "묵어")}, got   # 서울역/부산역은 자모 3개 이상 차이. 끝 음절만 다른 낱말(파트나/파트너)은 조사·어미 규칙에 걸려 못 잡는다
    print("ok")


if __name__ == "__main__":
    main()
