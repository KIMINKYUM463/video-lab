"""analyze/cutaudit.py 정답 검증. 실행: python tests/test_cutaudit.py

1) 합성 소리(정답을 만들어 넣음):
   - 나감: 말 + 0.2초 감쇠 꼬리. 꼬리 앞에서 자르면 high, 고칠 값 = 바닥 + 0.03 근처. 쉼에서 자르면 ok. 말 시작 직후에서 나가면 mode B(당김).
   - 들어옴: 말 한가운데서 시작 → A(첫소리 잘림), 바닥까지 가는 쉼 앞 조각 → B, 방 소음(−25dB) 때문에 바닥까지 안 가는 쉼 앞 조각 → B(SOFT 규칙).
   - 파일 끝 근처 들어옴(색인 넘침 없음).
2) 어댑터: AI윙스랩 jobs 폴더(catalog·원본·build/<구간>), 인터뷰 build(.wav 질문 음성 건너뜀, 's3_' 접두사, srcmap), 일반 EDL(dict·list, 상대 경로, 잘못된 구간).
3) 렌더 전 검사 끝까지: STT 단어 끝(감쇠 전)에서 자른 EDL → high 2곳 → suggest() 값으로 다시 재면 medium 이상 0.
4) 렌더 후 검사: 편집 목록대로 이어 붙인 완성 wav → lag 0, 둘째 클립 앞에 0.1초 무음을 넣은 완성본 → 둘째·셋째 클립 lag +0.10.
6) judge_head(qc5): 합성 M(틈 건너 첫 음절)·T(앞 단어 꼬리 + 쉼) 정답, 숨·딸깍·짧은 쉼·다른 단어는 ok. CUTAUDIT_SYS 가 있으면 공개 농수산 후킹 T 3곳.
5) CUTAUDIT_SYS(AI윙스랩 시스템 폴더)와 CUTAUDIT_TRUTH(cut-1223 fix_edl.json)가 있으면 12-23~27 5편 실측:
   사람이 고친 끝점 51곳을 모두 medium 이상으로 잡는지, 고칠 값이 ±0.05초 안인 비율 ≥ 90% 인지. 없으면 건너뜀(약 80초).
"""
import json, os, pathlib, sys, tempfile, wave
import numpy as np

LAB = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "analyze"))
import cutaudit as ca  # noqa: E402

SR = ca.SR
RNG = np.random.default_rng(0)


def speech(spans, total, noise=1e-4, tail=None):
    """spans: [(a, b)] 말(200Hz+배음, 크기 0.3). tail: [(t, 길이)] t 부터 지수 감쇠 꼬리. 바닥 잡음 noise"""
    t = np.arange(0, total, 1 / SR)
    env = np.zeros_like(t)
    for a, b in spans: env[(t >= a) & (t < b)] = 1
    for a, d in tail or []: m = (t >= a) & (t < a + d); env[m] = np.maximum(env[m], np.exp(-(t[m] - a) * 15))
    tone = np.sin(2 * np.pi * 200 * t) + .5 * np.sin(2 * np.pi * 400 * t) + .3 * np.sin(2 * np.pi * 900 * t)
    return (tone * env * .2 + RNG.normal(0, noise, len(t))).astype(np.float32)


def write_wav(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def test_judge_synthetic():
    s = ca.Src(speech([(.5, 1.0)], 2.0, tail=[(1.0, .2)]))
    o = ca.judge_out(s, .95); assert o["sev"] == "high" and o["mode"] == "A" and o["tail"] >= .2 and 1.15 <= o["fix"] <= 1.3, o
    assert ca.judge_out(s, 1.4)["sev"] == "ok"
    i = ca.judge_in(s, .7); assert i["sev"] == "high" and i["mode"] == "A" and .18 <= i["lost"] <= .22 and i["fix"] <= .5, i
    o = ca.judge_out(s, .53); assert o["mode"] == "B" and o["fix"] <= .56, o   # 말 시작 0.03초 뒤에서 나감 = 다음 말 조각
    assert ca.judge_in(s, .45)["sev"] == "ok"
    assert ca.judge_in(s, .02)["note"] == "원본 시작" and ca.judge_out(s, 2.0)["note"] == "원본 끝"
    # 앞말 조각: 0.5~1.0 말, (쉼) 1.2~1.5 말. 0.9 에서 들어오면 0.1초 조각 → 다음 말 0.1초 앞
    s = ca.Src(speech([(.5, 1.0), (1.2, 1.5)], 2.0))
    i = ca.judge_in(s, .9); assert i["mode"] == "B" and i["sev"] == "high" and .09 <= i["frag"] <= .11 and 1.0 <= i["fix"] <= 1.16, i
    # 방 소음 −25dB 쉼(바닥까지 안 감): 말 0.3~0.8(조용한 앞 1초가 바닥을 정함) … 쉼 0.8~1.2 에 말소리 −25dB 소리 → SOFT 규칙으로 B
    x = speech([(.3, .8), (1.2, 2.0), (2.4, 3.2)], 4.0)
    t = np.arange(len(x)) / SR; room = (t >= .8) & (t < 1.2)
    x[room] += (np.sin(2 * np.pi * 150 * t[room]) * .2 * 10 ** (-25 / 20)).astype(np.float32)
    s = ca.Src(x)
    i = ca.judge_in(s, .7); assert i["mode"] == "B" and .09 <= i["frag"] <= .11 and 1.08 <= i["fix"] <= 1.16, i
    # 파일 끝 0.3초 앞 들어옴: 색인 넘침 없이 판정
    s = ca.Src(speech([(.5, 1.0), (1.2, 1.9)], 2.0)); ca.judge_in(s, 1.75)
    print("judge synthetic ok")


def levels(segs, total):
    """segs: [(a, b, dB)] 구간마다 말소리(크기 0.2 기준 dB) — 단어 사이 틈·작은 말을 정확히 넣는다"""
    t = np.arange(0, total, 1 / SR); env = np.zeros_like(t)
    for a, b, db in segs: env[(t >= a) & (t < b)] = 10 ** (db / 20)
    tone = np.sin(2 * np.pi * 200 * t) + .5 * np.sin(2 * np.pi * 400 * t) + .3 * np.sin(2 * np.pi * 900 * t)
    return (tone * env * .2 + RNG.normal(0, 1e-4, len(t))).astype(np.float32)


def test_misses_1229(tmp):
    """여행 4편 검수(12-29)에서 옛 판이 놓친 4종 (옛 cutaudit 로 돌리면 모두 실패한다: D:/video-lab-work/night1229/cut3/old_test.log)"""
    # 1) 음절 사이 −28dB 틈(0.03초)에서 끝냄 → 뒤 0.37초 말이 잘림. 옛 판: lx −28 이라 low
    s = ca.Src(levels([(.5, 1.0, 0), (1.0, 1.03, -28), (1.03, 1.4, 0)], 2.5))
    o = ca.judge_out(s, 1.03); assert o["sev"] == "high" and .3 <= o["cut"] <= .4 and 1.4 <= o["fix"] <= 1.46, o
    # 2) 고칠 값이 단어 사이 0.05초 틈이면 다음 바닥까지 (12-26 본론4 578.0 → 옛 제안 578.08, 실제 문장 끝 579.65)
    s = ca.Src(levels([(.3, 1.0, 0), (1.05, 1.5, 0)], 3.0))
    o = ca.judge_out(s, .9); assert o["sev"] == "high" and 1.5 <= o["fix"] <= 1.56, o
    s2 = ca.Src(levels([(.3, 1.0, 0), (1.05, 1.5, -20)], 3.0)); o = ca.judge_out(s2, .9)   # 이어진 소리에 또렷한 음절이 없으면(숨) 옮기지 않음; assert 1.0 <= o["fix"] <= 1.06, o
    # 3) 마지막 클립이 쉼 뒤 첫 단어 0.08초에서 끝남 → 늘린다(옛 판: B 로 보고 줄이라고 함. outro 31.233 '감사합니다' → 31.22)
    x = levels([(.2, 1.2, 0), (1.5, 2.1, 0)], 3.0); src = tmp / "end.wav"; write_wav(src, x)
    r = ca.audit([dict(src=str(src), key="e", sec="outro", a=.2, b=1.58, T=0.0)])
    assert r["end"]["sev"] == "high" and r["end"]["mode"] == "A" and 2.1 <= r["end"]["fix"] <= 2.16, r["end"]
    o = ca.judge_out(ca.Src(x), 1.58); assert o["mode"] == "B" and 1.45 <= o["fix"] <= 1.5, o   # 중간 이음은 그대로 B(다음 말 시작 0.03초 앞)
    # 4) 말 한가운데서 들어왔고 곧 쉼, 다음 말은 작게(−25dB) 0.9초 뒤 → 앞말 조각 B(뒤로). 옛 판: A 로 보고 0.5초 앞으로(앞 문장 끝말을 끌어들임)
    s = ca.Src(levels([(.2, 1.0, 0), (1.9, 2.6, -25), (2.6, 3.4, 0)], 4.0))
    i = ca.judge_in(s, .8); assert i["mode"] == "B" and i["sev"] == "high" and 1.75 <= i["fix"] <= 1.85, i
    # 5) 조용한 틈(0.1초)에서 들어왔지만 첫 말(0.6초) 뒤 0.9초 쉼 = 앞 문장 끝말 C. 받아쓰기 문장 끝 단어(이르게 적힘) 있으면 high, 없으면 medium
    segs = [(.2, 1.2, 0), (1.3, 1.9, 0), (2.8, 3.8, 0)]
    s = ca.Src(levels(segs, 4.0), [dict(w="가요.", s=1.2, e=1.6), dict(w="다음", s=2.5, e=3.0)])
    i = ca.judge_in(s, 1.25); assert i["mode"] == "C" and i["sev"] == "high" and .55 <= i["frag"] <= .65 and 2.65 <= i["fix"] <= 2.75, i
    i = ca.judge_in(s, 1.30); assert i["mode"] == "C", i   # 말 시작 바로 앞(ly 큼)에서 들어와도 같다
    assert ca.judge_in(ca.Src(levels(segs, 4.0)), 1.25)["sev"] == "medium"
    assert ca.judge_in(ca.Src(levels([(.2, 1.2, 0), (1.3, 1.9, 0), (2.25, 3.8, 0)], 4.0)), 1.25)["sev"] == "ok"   # 뒤 쉼 0.35초 = 문장 안 쉼
    assert ca.judge_in(ca.Src(levels([(.2, 1.0, 0), (1.3, 1.9, 0), (2.8, 3.8, 0)], 4.0)), 1.25)["sev"] == "ok"    # 앞 쉼 0.3초 = 새 문장 시작
    # 6) 클립 전체가 앞말 조각이면 시작을 옮기지 않고 '빼야 함' (12-28 본론1 545.2~545.733)
    x = levels([(.2, 1.0, 0), (1.9, 2.6, -25), (2.6, 3.4, 0)], 4.0); src = tmp / "frag.wav"; write_wav(src, x)
    c = [dict(src=str(src), key="f", sec="", a=.2, b=.6, T=0.0), dict(src=str(src), key="f", sec="", a=.8, b=1.2, T=.4), dict(src=str(src), key="f", sec="", a=2.7, b=3.4, T=.8)]
    r = ca.audit(c); f = ca.suggest(c, r)
    assert f[1]["a"] == .8 and "빼야" in r["cuts"][1]["in"]["note"], (f, r["cuts"][1])
    print("misses 1229 ok")


def test_adapters(tmp):
    src = tmp / "a.wav"; write_wav(src, speech([(.5, 1.0)], 3.0))
    # AI윙스랩 jobs: <시스템>/jobs/<날짜>/build/<구간>, <시스템>/catalog.json, <시스템>/../원본/<path>
    sysd = tmp / "root" / "시스템"; job = sysd / "jobs" / "2026-01-01"; (sysd.parent / "원본" / "x").mkdir(parents=True); sysd.mkdir()
    write_wav(sysd.parent / "원본" / "x" / "a.mp4", speech([(.5, 1.0)], 3.0))   # 확장자는 mp4, 내용은 wav(ffmpeg 이 내용으로 읽음)
    (sysd / "catalog.json").write_text(json.dumps([{"key": "k1", "path": "x/a.mp4"}]), encoding="utf-8")
    for sec, clips, frames in (("hook", [dict(src="k1.mp4", srcStart=.2, start=0, dur=.5), dict(src="sfx.mp4", srcStart=0, start=.5, dur=.1)], 18),
                               ("intro", [dict(src="k1.mp4", srcStart=1.3, start=.3, dur=.6), dict(src="k1.mp4", srcStart=1.0, start=0, dur=.3)], 27)):
        d = job / "build" / sec; d.mkdir(parents=True)
        (d / "audio.json").write_text(json.dumps(dict(clips=clips)), encoding="utf-8")
        (d / "props.json").write_text(json.dumps(dict(durationInFrames=frames, fps=30)), encoding="utf-8")
    c = ca.from_jobs(job)
    assert [(x["sec"], x["key"], x["a"], round(x["b"], 3), x["T"]) for x in c] == [("hook", "k1", .2, .7, 0), ("intro", "k1", 1.0, 1.3, .6), ("intro", "k1", 1.3, 1.9, .9)], c
    assert c[0]["src"].endswith("a.mp4") and c[0]["stt"].endswith("k1.json")
    r = ca.audit(c); assert r["cuts"][2]["contiguous"] and "out" not in r["cuts"][2] and r["cuts"][1]["contiguous"] is False
    # 인터뷰 build: s3_ 접두사, .wav 질문 음성, srcmap 파일
    b = tmp / "ib"; (b / "body").mkdir(parents=True)
    (b / "body" / "audio.json").write_text(json.dumps(dict(clips=[dict(src="s3_본론.mp4", srcStart=.1, start=0, dur=1.0), dict(src="s3_q_a_q02.wav", srcStart=0, start=1.25, dur=1.0),
                                                                   dict(src="s3_본론.mp4", srcStart=1.6, start=1.0, dur=1.0)])), encoding="utf-8")
    (b / "body" / "props.json").write_text(json.dumps(dict(durationInFrames=60, fps=30)), encoding="utf-8")
    m = tmp / "srcmap.json"; m.write_text(json.dumps({"본론.mp4": str(src)}, ensure_ascii=False), encoding="utf-8")
    c = ca.from_build(b, ["hook", "body"], m)
    assert [(x["a"], x["b"], x["T"]) for x in c] == [(.1, 1.1, 0), (1.6, 2.6, 1.0)] and c[0]["src"] == str(src), c
    (tmp / "srcdir" / "본론").mkdir(parents=True); write_wav(tmp / "srcdir" / "본론" / "본론.mp4", np.zeros(SR, np.float32))
    assert ca.from_build(b, ["body"], src_dir=tmp / "srcdir")[0]["src"].endswith("본론.mp4")
    try: ca.from_build(b, ["body"], {}); raise AssertionError("원본 없음을 못 잡음")
    except FileNotFoundError: pass
    # 일반 EDL
    e = tmp / "e.json"; e.write_text(json.dumps({"clips": [{"src": "a.wav", "in": .2, "out": .7}, {"src": str(src), "in": 1.5, "out": 2.0, "sec": "body"}]}), encoding="utf-8")
    c = ca.from_edl(e); assert [(x["a"], x["b"], x["T"], x["sec"]) for x in c] == [(.2, .7, 0, ""), (1.5, 2.0, .5, "body")] and c[0]["src"] == str(tmp / "a.wav")
    e.write_text(json.dumps([["a.wav", .2, .7]]), encoding="utf-8"); assert ca.from_edl(e)[0]["b"] == .7
    e.write_text(json.dumps([["a.wav", .7, .2]]), encoding="utf-8")
    try: ca.from_edl(e); raise AssertionError("거꾸로 된 구간을 못 잡음")
    except ValueError: pass
    print("adapters ok")


def test_pre_post_render(tmp):
    # 원본: 문장 3개, 문장마다 끝 어미가 0.25초 감쇠(소리 끝 = 1.25, 3.05, 4.85 근처), 문장 사이 쉼
    x = speech([(.5, 1.2), (2.3, 3.0), (4.1, 4.8)], 6.0, tail=[(1.2, .25), (3.0, .25), (4.8, .25)])
    src = tmp / "src.wav"; write_wav(src, x)
    # 받아쓰기 단어 끝(감쇠 시작)에서 자른 편집: 문장1, 문장2 의 끝을 1.2, 3.0 에서 자름 → 말끝 잘림 2곳
    edl = [dict(src=str(src), key="s", sec="", a=.3, b=1.2, T=0.0), dict(src=str(src), key="s", sec="", a=2.1, b=3.0, T=.9), dict(src=str(src), key="s", sec="", a=3.9, b=5.4, T=1.8)]
    r = ca.audit(edl)
    hi = [(k, it["out"]) for k, it in enumerate(r["cuts"]) if it.get("out", {}).get("sev") == "high"]
    assert [k for k, _ in hi] == [1, 2], r["cuts"]
    S = ca.Src(x)
    for (k, o), want in zip(hi, (1.2, 3.0)):
        q = ca.run_below(S.lv, round(want * 100), round(want * 100) + 60, S.thr, 5) / 100   # 감쇠 꼬리가 바닥에 닿는 때(정답)
        assert abs(o["fix"] - (q + .03)) <= .011 and o["fix"] > want + .15, (o, q)
    fixed = ca.suggest(edl, r)
    r2 = ca.audit(fixed)
    assert all(ca.SEV[it["worst"]] < 2 for it in r2["cuts"]) and ca.SEV[r2["end"]["sev"]] < 2, r2
    # 렌더 후: 고친 목록대로 이어 붙인 완성본 → lag 0
    T, parts = 0.0, []
    for c in fixed: c["T"] = round(T, 3); seg = x[round(c["a"] * SR):round(c["b"] * SR)]; parts.append(seg); T += len(seg) / SR
    fin = tmp / "final.wav"; write_wav(fin, np.concatenate(parts + [np.zeros(SR // 2, np.float32)]))
    r3 = ca.audit(fixed, final=fin)
    lags = [it["final"]["lag"] for it in r3["cuts"]]
    assert all(l is not None and abs(l) <= .01 for l in lags), lags
    assert abs(r3["final"]["len"] - r3["final"]["edl_len"] - .5) < .02
    # 둘째 클립 앞에 0.1초 무음이 끼어든 완성본 → 둘째·셋째 lag +0.10
    bad = tmp / "bad.wav"; write_wav(bad, np.concatenate([parts[0], np.zeros(SR // 10, np.float32), *parts[1:], np.zeros(SR // 2, np.float32)]))
    lags = [it["final"]["lag"] for it in ca.audit(fixed, final=bad)["cuts"]]
    assert abs(lags[0]) <= .01 and all(abs(l - .10) <= .011 for l in lags[1:]), lags
    assert "어긋남" in ca.report(ca.audit(fixed, final=bad))
    print("pre/post render ok")


def test_real():
    sysd, truth = os.environ.get("CUTAUDIT_SYS"), os.environ.get("CUTAUDIT_TRUTH")
    if not (sysd and truth and pathlib.Path(sysd).exists() and pathlib.Path(truth).exists()):
        print("real: CUTAUDIT_SYS / CUTAUDIT_TRUTH 없음 → 건너뜀"); return
    T = json.loads(pathlib.Path(truth).read_text(encoding="utf-8")); srcs = {}; pos = hit = near = 0
    for d, items in T.items():
        if d == "note": continue
        clips = ca.from_jobs(pathlib.Path(sysd) / "jobs" / d, sysd); r = ca.audit(clips, srcs=srcs)
        J = {}   # (클립 번호, out/in) → 판정
        for k, it in enumerate(r["cuts"]):
            if "out" in it: J[(k - 1, "out")] = it["out"]
            if "in" in it: J[(k, "in")] = it["in"]
        J[(len(clips) - 1, "out")] = r["end"]
        for it in items:
            for side, n in (("out", 1), ("in", 0)):
                if it["new"][n] == it["old"][n]: continue
                pos += 1
                k = next(k for k, c in enumerate(clips) if c["key"].startswith(it["key"]) and abs((c["b"] if side == "out" else c["a"]) - it["old"][n]) < .02)
                j = J[(k, side)]; hit += ca.SEV[j["sev"]] >= 2; near += j["fix"] is not None and abs(j["fix"] - it["new"][n]) <= .05
    print(f"real: 사람이 고친 끝점 {pos} 중 medium 이상 {hit}, 고칠 값 ±0.05초 {near} ({near / pos:.0%})")
    assert pos == 51 and hit == pos and near / pos >= .9


def test_real_travel():
    """CUTAUDIT_SYS 가 있으면 공개된 여행 편(12-26·28-19) 검수가 찾은 놓침을 실제 원본으로 재현 (근거 lab/research/findings/2026-12-29_cut_misses.md)"""
    sysd = os.environ.get("CUTAUDIT_SYS")
    if not (sysd and (pathlib.Path(sysd) / "jobs" / "2026-12-28-19").exists()):
        print("real travel: CUTAUDIT_SYS 없음 → 건너뜀"); return
    srcs = {}
    def at(d, sec, key, side, t):
        c = ca.from_jobs(pathlib.Path(sysd) / "jobs" / d, sysd, [sec]); c = next(x for x in c if x["key"] == key)
        s = srcs.get(c["src"]) or srcs.setdefault(c["src"], ca.Src(c["src"], ca.load_words(c.get("stt"))))
        return ca.judge_out(s, t, end=side == "end") if side in ("out", "end") else ca.judge_in(s, t)
    o = at("2026-12-26-19", "body", "travel_body_본론4", "out", 578.0); assert abs(o["fix"] - 579.65) <= .05, o   # 옛 제안 578.08 → 사람 579.3 → 실제 끝 579.55
    for d in ("2026-12-26-19", "2026-12-28-19"):
        e = at(d, "outro", "travel2_outro_결론", "end", 31.233); assert e["sev"] == "high" and e["mode"] == "A" and 31.85 <= e["fix"] <= 31.97, e   # 옛 제안 31.22(줄임)
    print("real travel: 놓침 재현 ok (미공개 편 사례는 night1229/cut3/bin/check_upcoming.py)")


def test_head():
    """qc5 judge_head(들어옴 머리). M = 단어 안 틈에서 시작해 첫 음절 잘림, T = 앞 단어 꼬리 + 쉼 뒤 첫말. judge_in 은 둘 다 ok/low 로 본다."""
    W = [dict(w="숫자를", s=1.8, e=2.9)]   # stt 는 실제보다 이름(lag 0.2 로 넘김)
    s = ca.Src(levels([(2.0, 2.15, 0), (2.21, 3.0, 0)], 4.0), W)
    h = ca.judge_head(s, 2.18, .2); assert h["mode"] == "M" and h["sev"] == "high" and abs(h["fix"] - 1.97) < .015, h
    assert ca.judge_in(s, 2.18)["mode"] != "A"                        # 옛 판정은 첫소리 잘림(A)으로 못 봄(합성에선 뒤 쉼 때문에 C)
    assert ca.judge_head(s, 1.97, .2)["sev"] == "ok"                 # 고친 자리 다시 재면 그대로
    s = ca.Src(levels([(2.0, 2.15, -24), (2.21, 3.0, 0)], 4.0), W)  # 숨(−24dB) 덩어리는 음절이 아님
    assert ca.judge_head(s, 2.18, .2)["sev"] == "ok"
    s = ca.Src(levels([(2.0, 2.15, 0), (2.21, 3.0, 0)], 4.0), [dict(w="네", s=1.75, e=1.95), dict(w="그래서", s=2.0, e=2.9)])
    assert ca.judge_head(s, 2.18, .2)["mode"] != "M"                # 첫 음절이 다른 단어(앞말)
    # T: 말 0.5~1.80 | 틈 0.03 | 꼬리 1.83~2.05 | 쉼 0.55(방 소음 −28dB — 농수산 원본처럼, 그래서 옛 C 규칙의 '뒤 쉼'이 안 잡힘) | 다음 말 2.6~
    segs = [(.5, 1.80, 0), (1.83, 2.05, 0), (2.05, 2.6, -28), (2.6, 3.5, 0)]
    W = [dict(w="해볼게요", s=1.35, e=1.80), dict(w="원래", s=2.35, e=3.0)]   # 실제 = stt + 0.25
    s = ca.Src(levels(segs, 4.0), W)
    h = ca.judge_head(s, 1.80, .25); assert h["mode"] == "T" and h["sev"] == "high" and h["word"] == "해볼게요" and 2.45 <= h["fix"] <= 2.55, h
    assert ca.judge_in(s, 1.80)["sev"] in ("ok", "low")
    assert ca.judge_head(ca.Src(levels(segs, 4.0)), 1.80, .25)["sev"] == "medium"                 # 받아쓰기 없으면 medium
    assert ca.judge_head(ca.Src(levels([(.5, 1.80, 0), (1.83, 2.05, 0), (2.2, 3.5, 0)], 4.0), W), 1.80, .25)["sev"] == "ok"   # 쉼 0.15초 = 단어 사이
    assert ca.judge_head(ca.Src(levels([(.5, 1.80, 0), (1.83, 1.84, 0), (2.6, 3.5, 0)], 4.0), W), 1.80, .25)["sev"] == "ok"   # 0.01초 딸깍
    assert ca.judge_head(ca.Src(levels(segs, 4.0), W), 2.55, .25)["sev"] == "ok"               # 쉼에서 들어옴(고친 자리)
    # T2: 앞말 끝 0.08초 틈에서 시작 → 문장 끝 낱말 하나(0.52초) 통째 + 방 소음 쉼 0.7초 → 다음 말
    segs = [(.5, 1.50, 0), (1.58, 2.10, 0), (2.10, 2.8, -28), (2.8, 3.6, 0)]
    W = [dict(w="켜두세요", s=1.33, e=1.85), dict(w="자", s=2.55, e=3.0)]
    h = ca.judge_head(ca.Src(levels(segs, 4.0), W), 1.53, .25); assert h["mode"] == "T" and h["how"] == "낱말" and 2.65 <= h["fix"] <= 2.75, h
    assert ca.judge_in(ca.Src(levels(segs, 4.0), W), 1.53)["sev"] in ("ok", "low")
    assert ca.judge_head(ca.Src(levels(segs, 4.0), [dict(w="그래서", s=1.33, e=1.85), dict(w="자", s=2.55, e=3.0)]), 1.53, .25)["sev"] == "ok"   # 문장 끝말 아님(짧은 첫말)
    assert ca.judge_head(ca.Src(levels([(.5, 1.10, 0), (1.58, 2.10, 0), (2.10, 2.8, -28), (2.8, 3.6, 0)], 4.0), W), 1.53, .25)["sev"] == "ok"   # 앞 쉼 0.48초 = 새 문장
    assert ca.judge_head(ca.Src(levels([(.5, 1.50, 0), (1.58, 2.10, -17), (2.10, 2.8, -28), (2.8, 3.6, 0)], 4.0), W), 1.53, .25)["sev"] == "ok"   # 또렷한 말소리 없음(숨)
    # T3: 말 한가운데서 시작, 0.7초 뒤 문장 끝 + 쉼 0.7초. judge_in 은 첫소리 잘림(A)으로 보고 앞으로 당기라 함
    segs = [(.5, 2.2, 0), (2.2, 2.9, -28), (2.9, 3.6, 0)]
    W = [dict(w="고르시면", s=1.0, e=1.6), dict(w="됩니다", s=1.6, e=1.95), dict(w="2단계", s=2.65, e=3.2)]
    h = ca.judge_head(ca.Src(levels(segs, 4.0), W), 1.5, .25); assert h["mode"] == "T" and h["how"] == "말 가운데" and 2.75 <= h["fix"] <= 2.85, h
    assert ca.judge_in(ca.Src(levels(segs, 4.0), W), 1.5)["mode"] != "B"
    assert ca.judge_head(ca.Src(levels([(.5, 1.8, 0), (1.8, 2.9, -28), (2.9, 3.6, 0)], 4.0), W), 1.5, .25)["sev"] == "ok"   # 0.4초 안 쉼은 judge_in B 몫
    print("head ok")


def test_head_real():
    """CUTAUDIT_SYS 가 있으면 공개된 농수산 후킹 3곳(클립 머리 '…게요' 꼬리, rebase 7차 검수 Whisper '갈게요'·'할게요'·'들게요') + 공개 여행 3곳 = T,
    음절 살린 시작(12-26-19 814.70)·딸깍(12-21-19 968.333)·숨(12-27-19 687.6) 은 ok."""
    sysd = os.environ.get("CUTAUDIT_SYS")
    if not (sysd and (pathlib.Path(sysd) / "jobs" / "2026-12-23").exists()):
        print("head real: CUTAUDIT_SYS 없음 → 건너뜀"); return
    def src(d, key):
        c = next(x for x in ca.from_jobs(pathlib.Path(sysd) / "jobs" / d, sysd) if x["key"] == key)
        return ca.Src(c["src"], ca.load_words(c.get("stt")))
    for d, key, y in (("2026-12-23", "farm_body_농수산5편_AI농수산커머스_5편", 655.2), ("2026-12-25", "farm_body_농수산6편_AI농수산커머스_6편", 595.0),
                      ("2026-12-26", "farm_body_농수산4편_AI농수산커머스_4편", 460.133)):
        h = ca.judge_head(src(d, key), y); assert h["mode"] == "T" and h["sev"] == "high" and h["fix"] > y + .3, (d, h)
    b5, b4 = src("2026-12-25-19", "travel_body_본론5"), src("2026-12-26-19", "travel_body_본론4")
    for s_, y, how in ((b5, 476.567, "말 가운데"), (b5, 676.6, "낱말"), (b4, 154.6, "낱말")):   # 공개 여행 편 머리 꼬리(Whisper '고르시면 됩니다.'·'켜두세요'·'인스타그램 해주세요', rebase 2~3차에서 뺀 조각)
        h = ca.judge_head(s_, y); assert h["mode"] == "T" and h["how"] == how, (y, h)
    assert ca.judge_head(b4, 814.7)["sev"] == "ok"
    assert ca.judge_head(src("2026-12-21-19", "travel_body_본론6"), 968.333)["sev"] == "ok"   # 0.01초 딸깍(Whisper 첫 말 '쿠팡' 정상)
    assert ca.judge_head(src("2026-12-27-19", "travel_body_본론8"), 687.6)["sev"] == "ok"    # 숨·잡음 덩어리(Whisper 머리 '자')
    print("head real: T 6/6, ok 3/3")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test_judge_synthetic(); test_head()
    with tempfile.TemporaryDirectory() as t:
        test_adapters(pathlib.Path(t)); test_pre_post_render(pathlib.Path(t)); test_misses_1229(pathlib.Path(t))
    test_real(); test_real_travel(); test_head_real()
    print("ALL OK")
