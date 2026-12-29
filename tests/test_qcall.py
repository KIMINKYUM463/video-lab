"""analyze/qcall.py 시험 — 정답이 있는 가짜 입력.
1. 형식 판별: catalog group 다수 / catalog 없을 때 테마 이름
2. 정규화: cutaudit·ghostqc·propsqc·overlapqc·transqc·subqc·loudness 결과 → 후보(심각도·고칠 값·편집점)
3. 묶기: 1.5초 안 시각 / 같은 편집점 / 떨어진 후보 / 시각 없는 소리 후보, 심각도순 정렬
4. 도구 실패 처리: 가짜 job(클립 없음) + 합성 mp4 로 main 실행 → 실패 도구는 보고서에 fail 로 적히고 나머지(loudness·overlapqc)는 끝까지 돈다
실행: python tests/test_qcall.py
"""
import json, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analyze"))
import qcall as q  # noqa: E402


def mkjob(root, theme, srcs, catalog=None):
    job = Path(root) / "시스템" / "jobs" / "2099-01-01"
    (job / "build" / "body").mkdir(parents=True)
    clips = [dict(src=f"{k}.mp4", srcStart=0, start=i * 5, dur=5) for i, k in enumerate(srcs)]
    (job / "build" / "body" / "props.json").write_text(json.dumps(dict(theme=theme, clips=clips, subs=[], events=[], dur=5 * len(srcs))), encoding="utf-8")
    (job / "concat.txt").write_text("file 'body.mp4'\n", encoding="utf-8")
    if catalog is not None:
        (job.parents[1] / "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
    return job


def test_format():
    with tempfile.TemporaryDirectory() as d:
        j = mkjob(d, "k4", ["t1", "t2", "f1"], [dict(key="t1", group="travel"), dict(key="t2", group="travel"), dict(key="f1", group="farm")])
        assert q.detect_format(j)[0] == "travel", q.detect_format(j)   # k4 는 둘 다 쓰는 테마 → 원본 group 이 이김
    with tempfile.TemporaryDirectory() as d:
        j = mkjob(d, "k4", ["f1", "f2", "t1"], [dict(key="t1", group="travel"), dict(key="f1", group="farm"), dict(key="f2", group="farm")])
        assert q.detect_format(j)[0] == "lecture"
    with tempfile.TemporaryDirectory() as d:
        assert q.detect_format(mkjob(d, "k10", ["x"]))[0] == "travel"
    with tempfile.TemporaryDirectory() as d:
        assert q.detect_format(mkjob(d, "k4", ["x"]))[0] == "lecture"
    print("format OK")


def test_normalize():
    ca = dict(cuts=[dict(sec="body", T=10.0, in_key="b", in_y=3.0, out_key="a", out_x=5.0, contiguous=False, worst="high",
                         out=dict(sev="high", mode="A", fix=5.31, lx=1, cut=0.3, chop=0, tail=0.2),
                         **{"in": dict(sev="ok", mode="", fix=None, ly=0, frag=0, lost=0)}, final=dict(lag=0.08, corr=0.9)),
                    dict(sec="body", T=20.0, in_key="c", in_y=1.0, out_key="b", out_x=9.0, contiguous=False, worst="medium",
                         out=dict(sev="ok", mode="", fix=None), **{"in": dict(sev="medium", mode="B", fix=1.4, ly=0, frag=0.2, lost=0)})],
              end=dict(sev="medium", mode="B", fix=7.0, key="c", x=6.0))
    r = q.from_cutaudit(ca)
    assert [(i["kind"], i["sev"]) for i in r] == [("나감A", "high"), ("lag", "medium"), ("들어옴B", "medium"), ("끝B", "medium")], r
    assert "5.31" in r[0]["fix"] and r[0]["edge"] == "a@5.0" and "1.4" in r[2]["fix"]
    assert r[3]["t0"] == 25.0 and r[3]["edge"] == "c@6.0"   # 마지막 클립 시작 20 + (끝 6 − 시작 1)
    g = q.from_ghostqc([dict(T=8.0, sec="body", text="안녕 하세요", word="하세요", kind="ghost", conf="확정", sev="medium", key="a", b=5.0, R=[5.1, 5.5], next="b@3.0"),
                        dict(T=9.0, sec="body", text="x", word="x", kind="ok", conf="추정", sev="ok", key="a", b=5.0)])
    assert len(g) == 1 and g[0]["edge"] == "a@5.0" and "하세요" in g[0]["fix"]
    # qc5: cutaudit 머리(M·T) 와 ghostqc 시작 쪽 유령(head·dup) — 도구 심각도 그대로, head/dup 은 클립 끝(b)이 없어 edge 없음
    h = q.from_cutaudit(dict(cuts=[dict(sec="hook", T=15.3, in_key="k", in_y=655.2, contiguous=False, worst="high", **{"in": dict(sev="low", mode="", fix=None)},
                                        head=dict(mode="T", sev="high", fix=655.97, blob=.26, pause=.61, word="해볼게요"))], end=dict(sev="ok")))
    assert [(i["kind"], i["sev"]) for i in h] == [("들어옴", "low"), ("머리T", "high")] and "655.97" in h[1]["fix"] and "꼬리" in h[1]["what"], h
    g = q.from_ghostqc([dict(T=8.0, sec="intro", text="하겠습니다", word="하겠습니다", kind="head", conf="추정", sev="medium", key="a", p=50.2, ep=-.01),
                        dict(T=9.0, sec="body", text="죠. 그럼", word="죠.", kind="dup", conf="추정", sev="medium", key="a", p=0.0, prev="거죠.")])
    assert [(i["kind"], i["sev"], i["edge"]) for i in g] == [("head", "medium", None), ("dup", "medium", None)] and "거죠." in g[1]["fix"], g
    p = q.from_propsqc(dict(candidates=[dict(type="badge", t0=1, t1=2, part="body", detail={}),
                                        dict(type="overflow", t0=3, t1=4, part="intro", detail=dict(what="lines", text="긴 줄", need=1000, w=850, fs=90)),
                                        dict(type="sub_text", t0=5, t1=6, part="body", detail=dict(text="s", px=200))]), "travel")
    assert [i["sev"] for i in p] == ["info", "high", "info"] and "76" in p[1]["fix"], p   # floor(90×850/1000)=76
    assert q.from_propsqc(dict(candidates=[dict(type="badge", t0=1, t1=2, detail={})]), "lecture")[0]["sev"] == "low"
    # card_small: 여행 medium(20개 중 맞음 15·틀림 0), 강의 info(10개 중 맞음 0). myth 는 card_text 로 나와 medium
    cs = dict(candidates=[dict(type="card_small", t0=1, t1=2, part="body", detail=dict(text="카드", px=90, small=120)),
                          dict(type="card_text", t0=3, t1=4, part="body", detail=dict(text="오해", px=300, what="myth"))])
    assert [i["sev"] for i in q.from_propsqc(cs, "travel")] == ["medium", "medium"]
    assert [i["sev"] for i in q.from_propsqc(cs, "lecture")] == ["info", "medium"]
    assert "작은 글자" in q.from_propsqc(cs, "travel")[0]["fix"]
    o = q.from_overlapqc(dict(candidates=[dict(type="overlap", t0=1, t1=1.5, n=1, score=5), dict(type="badge", t0=3, t1=4, n=2, score=2)]), "travel")
    assert [i["sev"] for i in o] == ["medium", "info"]
    t = q.from_transqc(dict(candidates=[dict(tier=x, type="dip", f0=0, f1=3, n=4, t0=0, t1=0.1) for x in ("A", "A2", "B", "C", "S")]))
    assert [i["sev"] for i in t] == ["medium", "low", "info", "info", "info"]
    s = q.from_subqc(dict(cands=[dict(t=1, kind="num", tag="replace", said="3", ref="5", sub_text="3개", fix="5개", unstable=False),
                                 dict(t=2, kind="num", tag="replace", said="3", ref="5", sub_text="3개", fix="5개", unstable=True)]))
    assert [i["sev"] for i in s] == ["medium", "low"]
    assert "원고" in s[0]["what"]
    h = q.from_subqc(dict(cands=[dict(t=1, kind="word", tag="rule", said="a", ref="b", sub_text="x", fix="y", unstable=False, hidden=True)]))
    assert [i["sev"] for i in h] == ["low"] and "숨은 자막" in h[0]["what"], h   # subqc 3차: 숨은 자막은 low
    # 원고 없는 검사(2026-12-29_subqc.md 2차): 종류별 문구·심각도
    tags = ["lex", "lex_space", "rule", "drop", "asr", "asr_missing", "asr_extra", "card", "asr_num", "split"]
    s2 = q.from_subqc(dict(cands=[dict(t=i, kind="word", tag=g, said="엠베서더" if g != "drop" else "", ref="앰배서더", sub_text="x", fix="y", unstable=False)
                                  for i, g in enumerate(tags)]))
    assert [i["sev"] for i in s2] == ["medium", "low", "medium", "medium", "low", "low", "low", "low", "medium", "low"], s2
    assert all("원고" not in i["what"] for i in s2), [i["what"] for i in s2]
    assert [i["sev"] for i in q.from_subqc(dict(cands=[dict(t=1, kind="word", tag="asr", said="a", ref="b", sub_text="x", fix="y", unstable=False)]), "lecture")] == ["info"]   # subqc 3차
    assert "사전" in s2[0]["what"] and "빠짐" in s2[3]["what"] and "받아쓰기" in s2[4]["what"] and "카드" in s2[7]["what"]
    # --asr 는 subqc 명령에만 붙는다
    cmd = lambda asr: next(c for n, c, *_ in q.plan(Path("j"), None, "travel", Path("o"), asr=asr) if n == "subqc")
    assert cmd(None)[-1] != "small" and cmd("small")[-2:] == ["--asr", "small"]
    lo = q.from_loudness(dict(integrated_lufs=-16.0, true_peak_dbtp=-0.5))
    assert [(i["kind"], i["sev"]) for i in lo] == [("lufs", "medium"), ("tp", "medium")]
    assert q.from_loudness(dict(integrated_lufs=-14.1, true_peak_dbtp=-1.6)) == []
    print("normalize OK")


def test_group():
    I = lambda t, tool, sev, edge=None: q.it(t, t, tool, "k", sev, "w", "f", edge)
    items = [I(10.0, "cutaudit", "high", "a@5.0"), I(7.0, "ghostqc", "medium", "a@5.0"), I(11.2, "propsqc", "low"),
             I(30.0, "overlapqc", "medium"), I(31.4, "transqc", "low"), I(33.0, "transqc", "low"), I(None, "loudness", "low")]
    g = q.group(items)
    assert [(x["t0"], x["sev"], x["tools"]) for x in g] == [
        (7.0, "high", ["cutaudit", "ghostqc", "propsqc"]),       # 같은 편집점(7.0↔10.0) + 1.5초 안(10.0↔11.2)
        (30.0, "medium", ["overlapqc", "transqc"]),               # 30.0↔31.4 묶음, 33.0 은 1.6초 떨어짐
        (None, "low", ["loudness"]), (33.0, "low", ["transqc"])], [(x["t0"], x["sev"], x["tools"]) for x in g]
    assert g[0]["items"][0]["tool"] == "cutaudit"   # 묶음 안도 심각도순
    # info 후보는 다리가 되지 않는다: 50.0 과 52.6 사이 51.3 info 가 있어도 따로
    g2 = q.group([I(50.0, "overlapqc", "medium"), I(51.3, "transqc", "info"), I(52.6, "propsqc", "low")])
    assert [(x["t0"], x["sev"]) for x in g2] == [(50.0, "medium"), (52.6, "low"), (51.3, "info")], g2
    print("group OK")


def test_failure():
    with tempfile.TemporaryDirectory() as d:
        job = mkjob(d, "k4", [])          # 클립·catalog 없음 → propsqc·cutaudit·ghostqc·transqc 실패
        mp4 = Path(d) / "v.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=3", "-f", "lavfi", "-i", "sine=f=440:d=3",
                        "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(mp4)], check=True)
        out = Path(d) / "out"
        r = q.main([str(job), "--mp4", str(mp4), "--out", str(out), "--skip", "subqc", "--timeout", "300"])
        st = {s["tool"]: s for s in r["tools"]}
        assert set(st) == {"propsqc", "cutaudit", "ghostqc", "overlapqc", "transqc", "loudness"}, st
        assert st["cutaudit"]["status"] == "fail" and st["cutaudit"]["error"], st["cutaudit"]   # 가짜 job 에 catalog·원본이 없어 FileNotFoundError
        assert st["loudness"]["status"] == "ok" and st["overlapqc"]["status"] == "ok", st
        md = (out / "qcall.md").read_text(encoding="utf-8")
        assert "| cutaudit | fail |" in md and "| loudness | ok |" in md and "subqc" in md, md[:800]
        assert any(i["tool"] == "loudness" for g in r["groups"] for i in g["items"])   # 사인파 음량은 목표 밖
        j = json.loads((out / "qcall.json").read_text(encoding="utf-8"))
        assert j["format"] == "lecture" and len(j["tools"]) == 6
        # 다시 읽기만(--reuse): 도구를 돌리지 않고 같은 결과
        r2 = q.main([str(job), "--mp4", str(mp4), "--out", str(out), "--skip", "subqc", "--reuse"])
        assert len(r2["groups"]) == len(r["groups"])
        assert [s["sec"] for s in r2["tools"]] == [s["sec"] for s in r["tools"]]   # 도구 실행 시간은 지난 실행 것을 이어받음
        assert [s["status"] for s in r2["tools"]] == [s["status"] for s in r["tools"]]
    print("failure OK")


if __name__ == "__main__":
    test_format(); test_normalize(); test_group(); test_failure()
    print("ALL OK")
