"""analyze/cutaudit.py 정답 검증. 실행: python tests/test_cutaudit.py

1) 합성 소리(정답을 만들어 넣음):
   - 나감: 말 + 0.2초 감쇠 꼬리. 꼬리 앞에서 자르면 high, 고칠 값 = 바닥 + 0.03 근처. 쉼에서 자르면 ok. 말 시작 직후에서 나가면 mode B(당김).
   - 들어옴: 말 한가운데서 시작 → A(첫소리 잘림), 바닥까지 가는 쉼 앞 조각 → B, 방 소음(−25dB) 때문에 바닥까지 안 가는 쉼 앞 조각 → B(SOFT 규칙).
   - 파일 끝 근처 들어옴(색인 넘침 없음).
2) 어댑터: AI윙스랩 jobs 폴더(catalog·원본·build/<구간>), 인터뷰 build(.wav 질문 음성 건너뜀, 's3_' 접두사, srcmap), 일반 EDL(dict·list, 상대 경로, 잘못된 구간).
3) 렌더 전 검사 끝까지: STT 단어 끝(감쇠 전)에서 자른 EDL → high 2곳 → suggest() 값으로 다시 재면 medium 이상 0.
4) 렌더 후 검사: 편집 목록대로 이어 붙인 완성 wav → lag 0, 둘째 클립 앞에 0.1초 무음을 넣은 완성본 → 둘째·셋째 클립 lag +0.10.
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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test_judge_synthetic()
    with tempfile.TemporaryDirectory() as t:
        test_adapters(pathlib.Path(t)); test_pre_post_render(pathlib.Path(t))
    test_real()
    print("ALL OK")
