"""analyze/ghostqc.py 정답 검증. 실행: python tests/test_ghostqc.py

1) 합성 job(AI윙스랩 jobs 구조: catalog·원본·stt·build/<구간>/props.json): 60초 말(단어 0.4초, 문장 사이 0.8초 쉼),
   stt 는 실제보다 0.25초 이르고 쉼 뒤 첫 단어는 시작을 쉼 속으로 0.5초 당겨 적는다(실제 Whisper 와 같은 모양).
   - 문장 끝 쉼에서 자른 클립, 자막 끝에 다음 문장 첫 단어 → ghost 확정. 같은 자리를 cutaudit 은 ok(소리는 멀쩡) = 옛 도구로는 못 잡음.
   - 같은 단어를 바로 다음 클립이 말함 → early.  - 끝 단어가 클립 안에서 다 들림 → 보고 없음.  - 단어 한가운데서 자름 → partial.
   - heard(완성본 받아쓰기): 추정인 곳에서 없으면 확정, 있으면 partial. 한 글자 단어 포함 비교 안 함.
3) qc5 시작 쪽 유령(audit_head): 합성 head·dup 정답 + 진짜 첫 단어·앞 클립 자기 끝말·되풀이 아님은 안 잡음.
   GHOSTQC_V6(rebase 6차 빌드)가 있으면 공개 편 6차 유령 10줄, CUTAUDIT_SYS 가 있으면 공개 여행 3편 오탐 0.
2) CUTAUDIT_SYS 가 있으면 여행 3편(12-26·27·28-19) 검수 확정 유령 6건이 ghost 확정, 파형으로 '들림'으로 판정한 9건은 ghost 아님.
"""
import json, os, pathlib, sys, tempfile, wave
import numpy as np

LAB = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "analyze"))
import ghostqc as gq  # noqa: E402
import cutaudit as ca  # noqa: E402

SR = ca.SR
RNG = np.random.default_rng(1)


def make_job(tmp):
    """원본 60초: 문장 = 단어 5개(0.4초 말 + 0.15초 틈), 문장 사이 0.8초 쉼. 단어 이름 w0, w1, ... 문장 첫 단어는 'S<n>'"""
    real, t, n = [], 0.5, 0
    while t < 58:
        for j in range(5):
            real.append(dict(w=f"S{n}" if j == 0 else f"w{n}{j}", s=round(t, 2), e=round(t + .4, 2))); t += .55
        t += .8 - .15; n += 1
    tt = np.arange(0, 60, 1 / SR); env = np.zeros_like(tt)
    for w in real: env[(tt >= w["s"]) & (tt < w["e"])] = 1
    x = ((np.sin(2 * np.pi * 200 * tt) + .4 * np.sin(2 * np.pi * 500 * tt)) * env * .2 + RNG.normal(0, 1e-4, len(tt))).astype(np.float32)
    sysd = tmp / "root" / "시스템"; (sysd / "stt").mkdir(parents=True); (sysd.parent / "원본").mkdir(parents=True)
    with wave.open(str(sysd.parent / "원본" / "a.mp4"), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    (sysd / "catalog.json").write_text(json.dumps([{"key": "k1", "path": "a.mp4"}]), encoding="utf-8")
    stt = []
    for i, w in enumerate(real):   # 0.25초 이르게, 쉼 뒤 첫 단어는 시작을 0.5초 더 당김(쉼을 삼킴)
        s = w["s"] - .25 - (.5 if w["w"].startswith("S") and i else 0)
        stt.append(dict(w=w["w"], s=round(s, 2), e=round(w["e"] - .25, 2)))
    (sysd / "stt" / "k1.json").write_text(json.dumps([dict(words=stt)]), encoding="utf-8")
    return sysd, {w["w"]: w for w in real}, {w["w"]: w for w in stt}


def put(sysd, name, clips, subs):
    job = sysd / "jobs" / name; d = job / "build" / "body"; d.mkdir(parents=True)
    T = 0.0; cl = []
    for a, b in clips: cl.append(dict(src="k1.mp4", srcStart=a, start=round(T, 3), dur=round(b - a, 3))); T += b - a
    (d / "audio.json").write_text(json.dumps(dict(clips=cl)), encoding="utf-8")
    (d / "props.json").write_text(json.dumps(dict(clips=cl, subs=subs, dur=T, durationInFrames=round(T * 30), fps=30)), encoding="utf-8")
    return job


def test_synthetic(tmp):
    sysd, R, St = make_job(tmp)
    s3 = R["S3"]["s"]; end2 = R["w24"]["e"]   # 문장 2 끝(w24), 문장 3 첫 단어 S3
    b = round(end2 + .2, 3)                   # 쉼 한가운데에서 자름: stt 의 S3 시작(s3 − 0.75) 은 b − 0.12 보다 앞 → 편집 시스템은 자막에 넣는다
    assert St["S3"]["s"] < b - .12 < s3
    sub = lambda t0, t1, tx: dict(t0=t0, t1=t1, text=tx)
    # (1) 유령: 문장 2 + (S3 은 자막에만), 다음 클립은 문장 6 부터
    a6 = R["S6"]["s"] - .1; a0 = round(b - 5, 3); L1 = 5.0
    job = put(sysd, "ghost", [(a0, b), (a6, a6 + 3)], [sub(0, L1, "w21 w22 w23 w24 S3"), sub(L1, L1 + 3, "S6 w61")])
    clips, subs = gq.from_jobs(job, sysd)
    r = [x for x in gq.audit(clips, subs) if x["word"] == "S3"]
    assert r and r[0]["kind"] == "ghost" and r[0]["conf"] == "확정" and r[0]["sev"] == "medium", r
    assert .15 <= r[0]["o"] <= .35, r   # stt 어긋남 추정 ≈ 0.25
    j = ca.audit(clips)   # 옛 도구(cutaudit): 쉼에서 자른 곳이라 소리 판정은 ok → 유령을 못 잡는다
    assert j["cuts"][1]["out"]["sev"] == "ok", j["cuts"][1]
    # (2) 조기 표시: 다음 클립이 같은 원본 S3 직전부터(쉼만 줄임)
    job = put(sysd, "early", [(a0, b), (s3 - .1, s3 + 2)], [sub(0, L1, "w21 w22 w23 w24 S3"), sub(L1, L1 + 2, "w31 w32")])
    r = [x for x in gq.audit(*gq.from_jobs(job, sysd)) if x["word"] == "S3"]
    assert r and r[0]["kind"] == "early" and r[0]["sev"] == "low", r
    # (3) 끝 단어가 다 들림(자막에도 S3 없음): 보고 없음
    job = put(sysd, "fine", [(a0, b), (a6, a6 + 3)], [sub(0, L1, "w21 w22 w23 w24"), sub(L1, L1 + 3, "S6 w61")])
    assert gq.audit(*gq.from_jobs(job, sysd)) == []
    # (4) 단어 한가운데서 자름: w24 반만 → partial
    m = round(R["w24"]["s"] + .2, 3); job = put(sysd, "partial", [(a0, m), (a6, a6 + 3)], [sub(0, m - a0, "w21 w22 w23 w24"), sub(m - a0, m - a0 + 3, "S6 w61")])
    r = [x for x in gq.audit(*gq.from_jobs(job, sysd)) if x["word"] == "w24"]
    assert r and r[0]["kind"] == "partial", r
    # (5) heard: 추정(partial) 인 곳에 받아쓰기 단어가 없으면 유령 확정, 있으면 그대로
    Te = m - a0
    assert gq.audit(*gq.from_jobs(job, sysd), heard=[dict(w="w23", s=Te - .6, e=Te - .2)])[0]["kind"] == "ghost"
    assert gq.audit(*gq.from_jobs(job, sysd), heard=[dict(w="w24", s=Te - .2, e=Te)])[0]["kind"] == "partial"
    assert not gq.in_heard([dict(w="그런데", s=1, e=2)], "그", 1.2) and gq.in_heard([dict(w="멈추", s=1, e=2)], "멈추고", 1.2)
    print("synthetic ok")


def test_real():
    sysd = os.environ.get("CUTAUDIT_SYS")
    if not (sysd and (pathlib.Path(sysd) / "jobs" / "2026-12-28-19").exists()):
        print("real: CUTAUDIT_SYS 없음 → 건너뜀"); return
    want = {   # (편, 클립 원본 끝, 단어): 기대  — 근거 lab/research/findings/2026-12-29_cut_misses.md 유령 표
        ("2026-12-26-19", 86.767, "소개할"): "ghost", ("2026-12-26-19", 171.5, "그래서"): "ghost", ("2026-12-26-19", 825.6, "배경음악은"): "ghost",
        ("2026-12-26-19", 1093.3, "영상을"): "ghost", ("2026-12-27-19", 584.233, "5마디면"): "ghost", ("2026-12-28-19", 272.833, "두"): "ghost",
        ("2026-12-26-19", 56.1, "거예요."): "-", ("2026-12-26-19", 621.067, "드려요."): "-", ("2026-12-28-19", 86.933, "드립니다."): "-",
        ("2026-12-28-19", 184.733, "없습니다."): "-", ("2026-12-28-19", 216.267, "해요."): "-", ("2026-12-28-19", 224.367, "것."): "-",
        ("2026-12-28-19", 335.467, "숫자예요."): "-", ("2026-12-28-19", 406.567, "거죠."): "-", ("2026-12-28-19", 603.833, "두세요."): "-",
    }
    srcs, got = {}, {}
    for d in sorted({k[0] for k in want}):
        job = pathlib.Path(sysd) / "jobs" / d
        for r in gq.audit(*gq.from_jobs(job, sysd), srcs=srcs, heard=gq.load_heard(job)): got[(d, round(r["b"], 3), r["word"])] = r
    for k, v in want.items():
        r = got.get(k)
        if v == "ghost": assert r and r["kind"] == "ghost" and r["conf"] == "확정", (k, r)
        else: assert r is None or r["kind"] != "ghost", (k, r)
    print(f"real: 확정 유령 6/6, 들림 9/9 (전체 유령 보고 {sum(r['kind'] == 'ghost' for r in got.values())})")


def test_head_synthetic(tmp):
    """qc5 audit_head: 앞 문장 끝말(stt 시작이 클립 앞, 끝이 클립 시작 +0.15초 전)이 클립 자막 줄 머리에 있으면 head, 받아쓰기 되풀이('…다' 뒤 '다')는 dup"""
    sysd, R, St = make_job(tmp)
    st = json.loads((sysd / "stt" / "k1.json").read_text(encoding="utf-8"))[0]["words"]
    for w in st:   # 문장 끝 단어에 '다' 를 붙여 문장 끝말로
        if w["w"].endswith("4"): w["w"] += "다"
    e24 = next(w for w in st if w["w"] == "w24다")
    dup = dict(w="다", s=e24["e"], e=round(e24["e"] + .15, 2)); st.insert(st.index(e24) + 1, dup)
    (sysd / "stt" / "k1.json").write_text(json.dumps([dict(words=st)]), encoding="utf-8")
    sub = lambda t0, t1, tx: dict(t0=t0, t1=t1, text=tx)
    a1, b1 = R["S0"]["s"] - .1, R["w04"]["e"] + .2; L1 = round(b1 - a1, 3)
    p = round(R["w24"]["e"] - .05, 3)   # w24 소리 거의 다 클립 앞: stt 끝 − p = −0.2
    job = put(sysd, "head", [(a1, b1), (p, p + 3)], [sub(0, L1, "S0 w01 w02 w03 w04다"), sub(L1, L1 + 3, "w24다 S3 w31")])
    r = gq.audit_head(*gq.from_jobs(job, sysd))
    assert [x["word"] for x in r if x["kind"] == "head"] == ["w24다"] and r[0]["ep"] < 0, r
    job = put(sysd, "nohead", [(a1, b1), (p, p + 3)], [sub(0, L1, "S0 w01 w02 w03 w04다"), sub(L1, L1 + 3, "S3 w31")])
    assert [x for x in gq.audit_head(*gq.from_jobs(job, sysd)) if x["kind"] == "head"] == []
    q = round(R["S3"]["s"] - .02, 3)   # 진짜 첫 단어 S3: stt 시작 < q 이지만 끝 − q = 0.17 이고 문장 끝말 아님
    job = put(sysd, "real", [(a1, b1), (q, q + 3)], [sub(0, L1, "S0 w01 w02 w03 w04다"), sub(L1, L1 + 3, "S3 w31 w32")])
    assert gq.audit_head(*gq.from_jobs(job, sysd)) == []
    # 합쳐진 줄: 앞 클립 줄 끝에 붙은 유령은 잡고, 앞 클립 자기 끝말(같은 글자)은 안 잡음
    a2, b2 = R["S5"]["s"] - .1, R["w53"]["e"] + .1; L2 = round(b2 - a2, 3)   # 앞 클립은 다른 자리(실제 6차 유령 꼴: 앞 줄 '…들거든요' + 유령 '하겠습니다')
    job = put(sysd, "merged", [(a2, b2), (p, p + 3)], [sub(0, L2 + .05, "S5 w51 w52 w53 w24다"), sub(L2 + .05, L2 + 3, "S3 w31")])
    r = gq.audit_head(*gq.from_jobs(job, sysd)); assert [x["word"] for x in r] == ["w24다"], (r, gq.from_jobs(job, sysd))
    a0, b0 = R["S2"]["s"] - .1, R["w24"]["e"] + .1   # 앞 클립이 w24 를 들려줌 → 그 줄 끝 w24다 는 앞 클립 것
    job = put(sysd, "own", [(a0, b0), (R["S6"]["s"] - .1, R["S6"]["s"] + 3)], [sub(0, b0 - a0, "S2 w21 w22 w23 w24다"), sub(b0 - a0, b0 - a0 + 3, "S6 w61")])
    assert gq.audit_head(*gq.from_jobs(job, sysd)) == []
    # dup: 'w24다' 바로 뒤 '다'(되풀이)가 줄 머리에
    d0 = R["w24"]["s"] - .3
    job = put(sysd, "dup", [(d0, d0 + 4)], [sub(0, .55, "w24다"), sub(.55, 4, "다 S3 w31")])
    r = gq.audit_head(*gq.from_jobs(job, sysd)); assert [(x["kind"], x["word"]) for x in r] == [("dup", "다")], r
    job = put(sysd, "nodup", [(d0, d0 + 4)], [sub(0, .55, "w24다"), sub(.55, 4, "S3 w31")])
    assert gq.audit_head(*gq.from_jobs(job, sysd)) == []
    assert gq.tok_eq("숏폼부터", "쇼폼부터") and not gq.tok_eq("자", "다") and not gq.tok_eq("2만원", "3만원") and gq.FINAL("됩니다") and gq.FINAL("죠.") and not gq.FINAL("첫")
    print("head synthetic ok")


def test_head_real():
    """GHOSTQC_V6(rebase 6차 빌드 시스템 폴더, 예 D:/video-lab-work/night1229/rtest/new6/시스템)가 있으면 공개 편의 6차 유령 줄
    (rebase 렌더 검수 3차 Whisper '안 들림' 확정)을 head/dup 로 잡고, Whisper 로 들린 진짜 줄('써줘'·'누르시고')은 안 잡는지.
    CUTAUDIT_SYS(공개판 빌드)가 있으면 공개 여행 3편에서 head/dup 0."""
    v6 = os.environ.get("GHOSTQC_V6")
    if v6 and (pathlib.Path(v6) / "jobs" / "2026-12-21-19").exists():
        want = {("2026-12-16", "하겠습니다"), ("2026-12-16", "됩니다"), ("2026-12-17", "거예요."), ("2026-12-19-19", "있습니다"), ("2026-12-19-19", "죠."),
                ("2026-12-21-19", "하겠습니다"), ("2026-12-21-19", "마시고요"), ("2026-12-21-19", "해보세요"), ("2026-12-21-21", "에요."), ("2026-12-25-19", "같습니다.")}
        got, srcs = set(), {}
        for d in sorted({d for d, _ in want}):
            got |= {(d, r["word"]) for r in gq.audit_head(*gq.from_jobs(pathlib.Path(v6) / "jobs" / d, v6), srcs)}
        assert want <= got, want - got
        assert not {w for d, w in got if w in ("써줘", "누르시고")}, got
        print(f"head real v6: 유령 {len(want)}/{len(want)}, 전체 보고 {len(got)}")
    else:
        print("head real v6: GHOSTQC_V6 없음 → 건너뜀")
    sysd = os.environ.get("CUTAUDIT_SYS")
    if sysd and (pathlib.Path(sysd) / "jobs" / "2026-12-27-19").exists():
        srcs = {}
        for d in ("2026-12-25-19", "2026-12-26-19", "2026-12-27-19"):
            r = gq.audit_head(*gq.from_jobs(pathlib.Path(sysd) / "jobs" / d, sysd), srcs); assert r == [], (d, r)
        print("head real 공개 여행 3편: 0")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as t:
        test_synthetic(pathlib.Path(t))
    with tempfile.TemporaryDirectory() as t:
        test_head_synthetic(pathlib.Path(t))
    test_real(); test_head_real()
    print("ALL OK")
