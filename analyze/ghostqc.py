"""자막 유령 단어 검사 — 클립 소리 범위 밖의 말이 자막에 남은 곳을 찾는다. 읽기만 한다.

왜: AI윙스랩 편집 시스템은 자막을 원본 받아쓰기(stt) 단어로 만든다(ed.add → chunks: 단어 시작 s 가 [클립 시작 −0.05, 클립 끝 −0.12) 이면 넣음).
    그런데 stt 단어 시각은 실제 소리보다 이르다(여행 원본 3개 20초 창 median +0.24~0.27초, 단어 끝은 0.25~0.6초).
    그래서 클립 끝 바로 뒤에서 말해지는(=잘려 나간) 단어가 자막 끝에 남는다(12-26~28 검수 '유령 단어' 확정 6, 추정 19).
    소리는 멀쩡해서 cutaudit 이 못 잡고 화면 도구도 모른다.
방법: 클립마다 자막에 들어갔을 끝 단어(stt)의 실제 소리 구간 R = [s+o, e+o] (o = 그 자리 stt 어긋남, 단어 구간 줄과 파형 말소리 줄을
    20초 창으로 맞춰 잼, −0.1~0.8초) 을 구하고, R 안 말소리(말소리 −25dB 위) 중 클립 안(≤ 원본 끝 b)에 있는 양 in, 밖 out 을 잰다.
    out ≥ 0.1초이고 in ≤ out×1/3 → 자막엔 있는데 이 클립에선 안 들림.
      kind ghost = 다른 클립에서도 안 들림(유령), early = 바로 다음 클립(같은 원본)에서 들림(자막만 먼저 뜸, low).
      in > out/3 이고 out ≥ 0.1 → partial(단어 일부가 잘림 → cutaudit 나감 판정 대상). 밖 소리가 바로 다음 클립에서 들리면 둘 다 early.
    conf '확정': 밖 ≥ 0.15초, 안 ≤ 0.05초, 단어 끝 추정(e+o)이 클립 안 마지막 말소리보다 0.3초 넘게 뒤(어긋남 오차 ±0.15 를 넘음),
      클립이 쉼에서 끝남(마지막 말소리 뒤 0.03초 이상). 나머지 '추정'(말하는 중에 자른 곳은 cutaudit 나감 판정을 같이 본다).
입력: AI윙스랩 jobs/<날짜> (build/<구간>/props.json 의 subs·clips, catalog.json, stt/<키>.json, ../원본). cutaudit.from_jobs 와 같은 구조.
출력: [dict(T=자막 줄 완성본 시작, sec, text, word, kind, conf, sev, key, s, e, o, b=클립 원본 끝, inn, out, next=다음 클립)]
  sev: ghost 확정 medium, ghost 추정 low, early low, partial medium(말끝 잘림이 같이 있음).
  heard.json(편집 시스템이 완성본을 다시 받아쓴 것)이 job 에 있으면 '추정'만 돕는다: 그 자리 받아쓰기에 단어가 없으면 ghost 확정, 있으면 partial.
사용: python analyze/ghostqc.py "D:/AI윙스랩_새소스/시스템/jobs/2026-12-26-19" [--json out.json] [--all]
테스트: python tests/test_ghostqc.py (합성 정답 + CUTAUDIT_SYS 가 있으면 여행 3편 확정 6건 재현)
적용 조건: 자막이 stt 단어로 만들어진 편집(AI윙스랩 시스템). 사람 말 원본. 배경음악 깔린 원본은 말소리 문턱이 안 맞는다.
  shortcut: 자막 단어 ↔ stt 단어는 글자(공백·부호 뺀) 포함으로 맞춘다 → TEXT_FIX 로 크게 바뀐 단어는 못 맞춰 빠진다(누락은 안전한 쪽).
"""
import json, pathlib, re, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cutaudit as ca  # noqa: E402

SECS = ca.SECS
norm = lambda s: re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def lag_grid(src, step=10.0, win=20.0):
    """src.words 단어 구간(1) 줄 vs 파형 말소리(−25dB 위) 줄을 step 초마다 win 초 창으로 맞춘 어긋남 [(초, 어긋남)]. 단어가 창의 20% 미만이면 뺌"""
    if getattr(src, "_lags", None) is not None: return src._lags
    lv = src.lv; n = len(lv); m = np.zeros(n)
    for w in src.words: m[max(0, round(w["s"] * 100)):round(w["e"] * 100)] = 1
    v = (lv > src.top - 25).astype(float); W = int(win * 100); out = []
    for a in range(20, n - W - 90, int(step * 100)):
        x = m[a:a + W]
        if x.sum() < W * .2: continue
        x = x - x.mean()
        sc = [(float(np.dot(x, v[a + d:a + d + W])), d) for d in range(-10, 81, 2)]
        best = max(sc)
        if best[1] in (-10, 80): continue   # 상한에 걸림 = 창 안에 말이 거의 없거나 게이트 무음
        out.append((a / 100 + win / 2, best[1] / 100))
    src._lags = out
    return out


def lag_at(src, t, span=60.0):
    """t ±span 초 창들의 어긋남 중앙값(3개 미만이면 원본 전체 중앙값 G), G ±0.1 로 자름. 창은 흔들린다(travel1 서론 20~30초 창 0.62, 이웃 0.2~0.24)"""
    g = lag_grid(src); allv = [l for _, l in g] or [.25]; near = [l for c, l in g if abs(c - t) <= span]
    G = float(np.median(allv))
    if len(near) < 3: return G
    return float(np.clip(np.median(near), G - .1, G + .1))   # 본론 3개 창 p10~p90 이 중앙값 ±0.1 안


def speech(src, a, b):
    """[a, b] 원본 초 안 말소리(말소리 −25dB 위) 길이(초)"""
    if b <= a: return 0.0
    return float((src.lv[max(0, round(a * 100)):max(0, round(b * 100))] > src.top - 25).sum()) / 100


def judge_word(src, w, b, o):
    R0, R1 = w["s"] + o, w["e"] + o
    inn, out = speech(src, R0, min(R1, b)), speech(src, max(R0, b), R1)
    kind = "" if out < .1 else "gone" if inn <= out / 3 else "partial"   # 0.1초 미만 밖 소리는 꼬리·숨(12-26 1048.133, 50.867)
    return kind, round(inn, 2), round(out, 2), (round(R0, 2), round(R1, 2))


def from_jobs(job_dir, sysdir=None, sections=SECS):
    """→ (clips, subs). clips = cutaudit.from_jobs, subs = [dict(sec, T0, T1, text)] 완성본 초"""
    job = pathlib.Path(job_dir); clips = ca.from_jobs(job, sysdir, sections); subs, off = [], 0.0
    for sec in sections:
        p = job / "build" / sec / "props.json"
        if not p.exists(): continue
        P = json.loads(p.read_text(encoding="utf-8"))
        subs += [dict(sec=sec, T0=round(off + u["t0"], 3), T1=round(off + u["t1"], 3), text=u["text"]) for u in P.get("subs", [])]
        off += P["durationInFrames"] / P.get("fps", 30)
    return clips, subs


def load_heard(job_dir):
    """편집 시스템이 완성본을 다시 받아쓴 heard.json([{w, s, e}] 완성본 초). 없으면 None"""
    p = pathlib.Path(job_dir) / "heard.json"
    return [dict(w=norm(w["w"]), s=w["s"], e=w["e"]) for w in json.loads(p.read_text(encoding="utf-8"))] if p.exists() else None


def in_heard(heard, word, T, span=1.5):
    """완성본 받아쓰기에서 T±span 안에 그 단어가 있나. 한 글자 단어는 같은 글자만(포함 비교는 '그'→'그런데' 처럼 틀림)"""
    nw = norm(word)
    return any(abs(h["s"] - T) <= span and (h["w"] == nw or (len(nw) > 1 and len(h["w"]) > 1 and (nw in h["w"] or h["w"] in nw))) for h in heard)


def audit(clips, subs, srcs=None, everything=False, heard=None):
    """heard(완성본 받아쓰기)가 있으면 파형만으로 '추정'인 곳의 결론을 돕는다: 유령 추정인데 heard 에 없으면 확정, 있으면 partial.
    heard 는 잘린 말도 채워 적는 일이 있어(12-27 '하겠습니[다]') '없음'만 강한 근거로 쓴다."""
    srcs = {} if srcs is None else srcs
    S = lambda c: srcs.get(c["src"]) or srcs.setdefault(c["src"], ca.Src(c["src"], ca.load_words(c.get("stt"))))
    res = []
    for k, c in enumerate(clips):
        src = S(c)
        if not src.words: continue
        nxt = clips[k + 1] if k + 1 < len(clips) else None
        if nxt and nxt["src"] == c["src"] and abs(nxt["a"] - c["b"]) < .05: continue   # 다음 클립이 바로 이어짐 = 컷 아님
        L = next((j for j in range(min(len(src.lv), round(c["b"] * 100)) - 1, max(0, round((c["b"] - 2) * 100)), -1) if src.lv[j] > src.top - 25), None)   # 클립 안 마지막 말소리
        L = (L + 1) / 100 if L is not None else c["b"] - 2
        ws = [w for w in src.words if c["a"] - .05 <= w["s"] < c["b"] - .12]   # 편집 시스템이 이 클립 자막에 넣는 단어(chunks 조건)
        o = lag_at(src, c["b"])
        for w in ws:
            if w["e"] + o + .12 < c["b"]: continue   # 끝에서 먼 단어는 들림
            kind, inn, out, R = judge_word(src, w, c["b"], o)
            if not kind and not everything: continue
            T = c["T"] + w["s"] - c["a"]; nw = norm(w["w"])
            line = next((u for u in subs if u["T0"] - .5 <= T <= u["T1"] + .5 and nw and nw in norm(u["text"])), None)
            if line is None and not everything: continue   # 자막에 없는 단어(subs=False 화면, 이미 들려준 말)
            other = [x for x in clips if kind and x["src"] == c["src"] and x is not c and speech(src, max(R[0], x["a"]), min(R[1], x["b"])) >= out / 2]
            if other and abs(other[0]["T"] - (c["T"] + c["b"] - c["a"])) < 1.0: kind = "early"   # 바로 다음 클립에서 들림(12-26 166.6 '숙소')
            elif kind == "gone": kind = "ghost"
            # 확정: 밖 소리 0.15초 이상·안 0.05초 이하이고, 단어 끝 추정(e+o)이 클립 안 마지막 말소리보다 0.3초 넘게 뒤(어긋남 오차 ±0.15 밖)
            conf = "확정" if kind in ("ghost", "early") and out >= .15 and inn <= .05 and R[1] - L >= .3 and c["b"] - L >= .03 else "추정"   # 말하는 중에 자른 곳은 cutaudit 몫
            hw = None
            if heard is not None and kind in ("ghost", "partial") and conf == "추정":
                hw = in_heard(heard, w["w"], c["T"] + c["b"] - c["a"])
                if not hw: kind, conf = "ghost", "확정"
                elif kind == "ghost": kind = "partial"
            sev = {"ghost": "medium" if conf == "확정" else "low", "early": "low", "partial": "medium"}.get(kind, "ok")
            res.append(dict(T=round(line["T0"] if line else T, 2), sec=c["sec"], text=line and line["text"], word=w["w"], kind=kind or "ok", conf=conf, sev=sev,
                            key=c["key"], s=w["s"], e=w["e"], o=round(o, 2), R=R, b=round(c["b"], 3), last=L, inn=inn, out=out,
                            heard=hw, next=nxt and f"{nxt['key']}@{round(nxt['a'], 3)}"))
    return res


def report(res):
    L = [f"{ca.mmss(r['T'])}  {r['sec']:5} {r['kind']:7} {r['conf']} {r['sev']:6} '{r['word']}'  자막[{r['text']}]  stt {r['s']:.2f}-{r['e']:.2f} +{r['o']:.2f} → 소리 {r['R'][0]}-{r['R'][1]}, "
         f"클립 끝 {r['b']} (안 {r['inn']}s / 밖 {r['out']}s) 다음 {r['next']}" for r in res if r["kind"] != "ok"]
    n = {k: sum(r["kind"] == k for r in res) for k in ("ghost", "early", "partial")}
    L.append(f"유령 {n['ghost']} (확정 {sum(r['kind'] == 'ghost' and r['conf'] == '확정' for r in res)}) · 조기 표시 {n['early']} · 끝 잘린 단어 {n['partial']}")
    return "\n".join(L)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="자막 유령 단어 검사 (원본 파형 + stt)")
    ap.add_argument("job"); ap.add_argument("--sys"); ap.add_argument("--json"); ap.add_argument("--all", action="store_true", help="판정 ok 인 끝 단어도 출력")
    a = ap.parse_args(argv)
    clips, subs = from_jobs(a.job, a.sys)
    r = audit(clips, subs, everything=a.all, heard=load_heard(a.job))
    if a.json: pathlib.Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(report(r))
    return r


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
