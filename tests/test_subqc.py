"""subqc 합성 테스트: 원고(원본 박힌 자막 OCR)와 완성본 자막을 대조해
동음 오기(replace word), OCR 자모 오독 모양(ocr_like), 숫자 값 다름(num), 숫자 표기만 다름(num_fmt), 받아쓰기에 있는데 자막에서 빠진 말(missing),
자막에만 있는 말(extra)을 내고, 띄어쓰기·문장부호 차이, Windows OCR 의 'AI'->'시' 오독, 말에도 없는 원고 말(편집이 자름),
한 읽기에만 있는 OCR 오독은 내지 않는지 본다. --screen(장표·카드 낱말 대조)과 원고 없는 대조(noref: 받아쓰기 투표·사전·규칙·카드)도 본다. 문장은 모두 지어낸 것(실제 영상 문구 아님)."""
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
    noref()
    print("ok")


def noref():
    """원고 자막 없이(2차): 받아쓰기 둘이 같게 들은 차이, 표기 사전, 규칙, 카드 낱말+받아쓰기. 문장은 지어낸 것."""
    subs = mk(["오늘은 바다 건노 섬으로", "파트너스 장점은 이거예요.", "숏폼 하나로 시작", "가서 묻고 나와요"])
    hw = lambda txt, t0: [dict(w=" " + w, s=t0 + k * 0.3, e=t0 + k * 0.3 + 0.25) for k, w in enumerate(txt.split())]
    h1 = hw("오늘은 바다 건너 섬으로 쿠팡 파트너스 장점은 이거에요.", 0) + hw("쇼폼 하나로 시작 가서 묻고 나와요", 4)
    h2 = hw("오늘은 바다 건너 섬으로 쿠팡 파트너스 장점은 이거예요", 0) + hw("쇼폰 하나로 시작 가서 묶고 나와요", 4)
    c = subqc.asr_vote(subs, [h1, h2])
    got = {(x["sub"], x["tag"], x["said"], x["ref"]) for x in c}
    assert (0, "asr", "건노", "건너") in got, c
    assert (1, "asr_missing", "", "쿠팡") in got, c                      # 줄 첫 낱말이 자막에서 빠짐
    assert not any(x["sub"] == 2 for x in c), c                          # 자막이 사전 표기(숏폼)면 받아쓰기 쪽이 틀림
    assert not any("예요" in x["said"] for x in c), c                    # 예요/에요만 다름
    assert not any(x["sub"] == 3 for x in c), c                          # 받아쓰기 둘이 서로 다르면(묻고/묶고) 투표 아님
    assert subqc.asr_vote(subs, [h1, hw("오늘은 바다 건노 섬으로", 0)]) == [] or all(x["sub"] != 0 for x in subqc.asr_vote(subs, [h1, hw("오늘은 바다 건노 섬으로", 0)]))
    # 3차: 소리가 같은 차이(연음·유음화), 받아쓰기 어절이 이웃 어절을 품은 것, 띄어 읽힌 수, 줄 첫머리 군말 빠짐은 후보 아님
    s3 = mk(["바다 넘어 섬으로", "농협한라봉 2위", "감귤을 판 분은 약", "월 5만 5천원부터요", "여러분 시작해요", "끝내면 안 돼요", "작목반은 같은", "이거 퀄리티 높지는 않아요", "9:16 비율로"])
    h3 = hw("바다 너머 섬으로 농협할라봉 2위 감귤을 판부는 약 월 55 ,000원부터요 자 여러분 시작해요 끝내는 안 돼요 장목반은 같은 요거 퀄리티 높진 않아요 9대 16 비율로", 0)
    assert subqc.asr_vote(s3, [h3, h3]) == [], subqc.asr_vote(s3, [h3, h3])
    # 3차 asr_num: 받아쓰기 하나만 다른 수를 들어도 후보, 띄어 읽힌 같은 수('6천 2백원'/'6 ,200원')는 아님
    s4 = mk(["한 세트에 약 17,000원이 남아요", "약 6천 2백원 빠져요"])
    n4 = subqc.num_heard(s4, [hw("한 세트에 약 만 7백원이 남아요 약 6천 2백원 빠져요", 0), hw("한 세트에 약 17,000원이 남아요 약 6 ,200원 빠져요", 0)])
    assert [(x["sub"], x["tag"], x["hearer"]) for x in n4] == [(0, "asr_num", 0)], n4
    # 사전: 자모 1~2개 다름 / 띄어쓰기만 다름 / 정확히 같으면 아님 / 여러 어절에 걸친 근사는 받아쓰기가 다르게 들었을 때만
    s2 = mk(["아고다 엠베서더를 보세요", "마이 리얼트립은 7%", "아고다 파트너스", "여기 어디예요?"])
    lx = {(x["sub"], x["tag"], x["ref"]) for x in subqc.lex_check(s2)}
    assert (0, "lex", "앰배서더를") in lx and (1, "lex_space", "마이리얼트립은") in lx and not any(k[0] == 2 for k in lx), lx
    assert {(x["said"], x["ref"]) for x in subqc.lex_check(mk(["첫째, 홈텍스에서 등록", "로켓 배송 써요"]))} == {("홈텍스에서", "홈택스에서"), ("로켓 배송", "로켓배송")}
    assert any(k[0] == 3 for k in lx) and not any(x["sub"] == 3 for x in subqc.noref_check(s2, [], [])), lx
    # 규칙: -엇- 오기, 줄 첫머리 조각('.3%', '원이'), '무엇'은 아님
    r = {(x["sub"], x["said"]) for x in subqc.rule_check(mk(["어제 먹엇다", "무엇을 볼까", ".3%로 늘었다", "원이 2만 원 아래로", "원래 그래요"]))}
    assert r == {(0, "먹엇다"), (2, ".3%로"), (3, "원이 2만")}, r
    # 카드 낱말: 카드 '묵고' 와 자모 1개 다른 자막 '묻고' 는 받아쓰기 하나라도 그 자리를 다르게 들었을 때만
    cards = [(7.0, "묵고 나온 뒤 정산")]
    assert {(x["sub"], x["ref"]) for x in subqc.card_check(subs, cards, [h2])} == {(3, "묵고")}
    assert subqc.card_check(subs, cards, [h1]) == []
    # 빠진 첫 낱말(drop): 클립 시작(원본 10.0)에 걸친 stt 단어가 그 클립 첫 자막 줄에도 앞 줄 끝에도 없으면 후보
    cl = [dict(src="a", a=0.0, b=5.0, T=0.0), dict(src="a", a=10.0, b=20.0, T=5.0), dict(src="a", a=20.0, b=30.0, T=15.0)]
    st = [dict(w="모든", s=9.8, e=10.4), dict(w="지금", s=19.7, e=20.3)]
    sd = [dict(i=0, t0=0.1, text="첫 줄"), dict(i=1, t0=5.05, text="건 링크에서 시작"), dict(i=2, t0=15.0, text="바로 해요")]
    d = subqc.drop_check(sd, cl, lambda c: st)
    assert [(x["sub"], x["ref"]) for x in d] == [(1, "모든")], d          # 15.0 은 원본이 이어지는 자리라 안 봄
    assert subqc.drop_check([dict(sd[0]), dict(sd[1], text="모든 건 링크에서")], cl[:2], lambda c: st) == []
    assert subqc.drop_check(sd[:2], cl[:2], lambda c: [dict(w="모든", s=9.6, e=10.05)]) == []   # 클립 안으로 0.1초도 안 들어옴
    # 3차: 앞 줄 끝에 고친 표기로 이미 있음(stt '모뜬' -> 앞 줄 '…모든'), 자막 시작 때 shout 가 떠 자막이 안 보임(hid0)
    assert subqc.drop_check([dict(sd[0], text="첫 줄 모든"), sd[1]], cl[:2], lambda c: [dict(w="모뜬", s=9.8, e=10.4)]) == []
    assert subqc.drop_check([sd[0], dict(sd[1], hid0=True)], cl[:2], lambda c: st) == []
    # 3차 규칙: 받침 없는 말 + '에요' -> '예요'. '아니에요'·'-이에요'·받침 있는 말('집에요')은 아님
    r = {(x["sub"], x["ref"]) for x in subqc.rule_check(mk(["방법은 두 가지에요", "그건 아니에요", "끝이에요", "집에요", "순서에요."]))}
    assert r == {(0, "가지예요"), (4, "순서예요.")}, r
    r = [(x["said"], x["ref"]) for x in subqc.rule_check(mk(["월 한 5 -6억", "2~3일", "많이 들더라구요", "켜 두시구요", "도구요"]))]
    assert r == [("5 -6억", "5~6억"), ("들더라구요", "들더라고요"), ("두시구요", "두시고요")], r
    # 3차 split: 한 낱말·수가 두 줄로 쪼개짐(틈 0.3초 넘으면 아님, 띄어 쓰는 사전 낱말 '쿠팡 파트너스' 는 아님)
    sp = mk(["상세 페이지랑 쇼핑", "숏폼까지 만들어요", "세트를 5만 2천", "9백원에 팔아요", "출고는 2월", "4일부터", "하는 방식은 쿠팡", "파트너스랑 같고"], dt=1.0)
    assert [x["sub"] for x in subqc.split_check(sp)] == [1, 3, 5], subqc.split_check(sp)
    sp[5] = dict(sp[5], t0=sp[5]["t0"] + 1.0)
    assert [x["sub"] for x in subqc.split_check(sp)] == [1, 3], subqc.split_check(sp)
    # 3차: 숨은 자막 비율(shout·punch·qcard 가 떠 있는 동안 자막을 안 그림)
    import json, tempfile
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); (d / "build" / "x").mkdir(parents=True)
        (d / "concat.txt").write_text("file 'x.mp4'\n", encoding="utf-8")
        (d / "build" / "x" / "props.json").write_text(json.dumps(dict(durationInFrames=300, subs=[dict(t0=0, t1=2, text="가"), dict(t0=2, t1=4, text="나"), dict(t0=6, t1=8, text="다")],
            events=[dict(type="shout", t0=1.0, t1=4.0), dict(type="ribbon", t0=6, t1=8)])), encoding="utf-8")
        ls = subqc.load_subs(d)
        assert [(u["hid"], u["hid0"]) for u in ls] == [(0.5, False), (1.0, True), (0.0, False)], ls


if __name__ == "__main__":
    main()
