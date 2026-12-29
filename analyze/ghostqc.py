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
  + 시작 쪽(audit_head): [dict(T, sec, text, word, kind=head|dup, conf=추정, sev=medium, key, p=클립 원본 시작, s, e, ep=e−p, inn, out[, prev])] — b 없음
  sev: ghost 확정 medium, ghost 추정 low, early low, partial medium(말끝 잘림이 같이 있음).
  heard.json(편집 시스템이 완성본을 다시 받아쓴 것)이 job 에 있으면 '추정'만 돕는다: 그 자리 받아쓰기에 단어가 없으면 ghost 확정, 있으면 partial.
시작 쪽(12-29 qc5, audit_head — main 은 기본으로 같이 돈다, 끄기 --no-head):
  head = 클립 시작 앞에서 시작한 stt 단어(편집 시스템이 첫머리에 되살린 앞 문장 끝말)가 그 클립 자막 줄 머리(또는 합쳐진 앞 줄 끝)에 있는데
         그 단어 stt 끝 − 클립 시작 < 0.15초이고 문장 끝말(…다·…요·…죠·부호) → 그 클립 소리에서 안 들림. sev medium.
  dup  = 받아쓰기 되풀이('거죠.' 뒤 '죠.')가 자막 줄 머리. sev medium.
  실측(rebase 6차 빌드 14편, 렌더 검수 Whisper 확정 유령 13줄): 잡음 11, 오탐 2(들리는 '합니다.'·'되시니까요'), 놓침 2('숏폼부터' — 문장 끝말 아님).
  7차·공개판 빌드 각 22편: 보고 0.
사용: python analyze/ghostqc.py "D:/AI윙스랩_새소스/시스템/jobs/2026-12-26-19" [--json out.json] [--all]
테스트: python tests/test_ghostqc.py (합성 정답 + CUTAUDIT_SYS 가 있으면 여행 3편 확정 6건 재현 + 공개 여행 3편 시작 쪽 0, GHOSTQC_V6 가 있으면 6차 유령 10줄)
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


HEAD_E = 0.15   # 머리 단어의 stt 끝 − 클립 시작 이 이보다 작으면 그 말 소리는 거의 다 클립 앞(잘려 나감)
FINAL = ca.FINAL   # 문장 끝말(앞 문장 꼬리). '첫'·'세'·'자'·'이' 같은 진짜 첫말 오탐(6차 36곳 중 26)을 거름


def tok_eq(a, b):
    """자막 토큰 ↔ stt 단어. 같은 글자, 또는 3글자 이상이고 한 글자만 다름(TEXT_FIX '쇼폼부터'→'숏폼부터')"""
    a, b = norm(a), norm(b)
    d = [(x, y) for x, y in zip(a, b) if x != y]
    return bool(a) and (a == b or len(a) == len(b) >= 3 and len(d) == 1 and all("가" <= ch <= "힣" for ch in d[0]))   # 숫자·영문 한 글자 차이는 다른 말(2만/3만)


def edge_line(subs, T, w, span=.3, prev_last=None):
    """클립 시작 T(완성본 초)의 머리 단어 w 가 보이는 자막 줄. 줄이 T 에서 시작하면(±0.6초) 첫 2토큰, 더 앞에서 시작해 T 를 덮으면(합쳐진 줄) 끝 2토큰에서만 찾는다.
    합쳐진 줄에서는 앞 클립 마지막 stt 단어 3개(prev_last)와 같은 토큰은 앞 클립 것으로 보고 뺀다.
    (줄 끝의 같은 말 '됩니다' 를 머리 단어로 잘못 맞춘 오탐 4곳: 12-21-21 274.9·12-17-19 38.933·12-20-07 167.467·12-26 100.0, Whisper 로 확인)"""
    for u in subs:
        if u["T0"] - span <= T + span and u["T1"] + span >= T:
            t = u["text"].split()
            t = t[:2] if abs(u["T0"] - T) <= .6 else [x for x in t[-2:] if not any(tok_eq(x, y) for y in prev_last or ())] if u["T0"] < T else []
            if any(tok_eq(x, w) for x in t): return u
    return None


def audit_head(clips, subs, srcs=None):
    """시작 쪽 유령(12-29 qc5): 자막 줄 글이 그 클립 자기 소리 머리에서 안 들리는 곳.
    head = 클립 시작 p 앞에서 시작한 stt 단어(s < p − 0.05, 편집 시스템이 '첫머리에 되살린' 단어)가 그 클립 자막 줄 머리/끝에 있는데,
      되살린 단어 중 마지막 단어의 stt 끝이 p + HEAD_E 전 = 그 말 소리는 거의 다 앞 클립 쪽(잘려 나감).
      rebase 6차 유령 '하겠습니다'·'됩니다'·'드실 거예요'·'있습니다'·'숏폼부터'·'마시고요'·'해보세요'·'같습니다.' 꼴. 파형 안/밖 말소리로는 못 가른다
      (유령 '있습니다' 안 .24 밖 0 / 진짜 '써줘' 안 .24 밖 .01 — rebase 7차) → stt 끝으로 가른다(유령 −0.12~+0.09, 진짜 '써줘' +0.27·'되시니까요' +0.12).
    dup = 받아쓰기 되풀이: stt 단어가 바로 앞 단어(0.05초 안에 이어짐) 끝 글자의 되풀이('거죠.' 뒤 '죠.', '쇼폼이에요.' 뒤 '에요.')인데 자막 줄 머리에 있음.
      소리는 앞 단어 하나뿐이다. 클립 경계와 상관없이 본다.
    → [dict(T, sec, text, word, kind=head|dup, conf, sev=medium, key, p, s, e, ep=e−p, inn, out)]. inn/out = 실제 소리 범위(stt+lag) 안 말소리, 클립 안/앞(참고값).
    shortcut: head 는 stt 끝 시각 하나에 기댄다. stt 끝이 소리보다 이른 자리면 진짜 첫 단어를 유령으로 볼 수 있다(medium, 사람 확인)."""
    srcs = {} if srcs is None else srcs
    S = lambda c: srcs.get(c["src"]) or srcs.setdefault(c["src"], ca.Src(c["src"], ca.load_words(c.get("stt"))))
    res = []
    for k, c in enumerate(clips):
        src = S(c)
        if not src.words: continue
        p = c["a"]; prev = clips[k - 1] if k else None
        head = not (prev and prev["src"] == c["src"] and abs(prev["b"] - p) < .05)   # 이어지는 클립 = 컷 아님
        if head:
            mine = lambda w: not (prev and prev["src"] == c["src"] and min(w["e"], prev["b"]) - max(w["s"], prev["a"]) >= (w["e"] - w["s"]) / 2)   # 바로 앞 클립이 들려주는 단어(그 줄 끝)는 뺌
            pl = [x["w"] for x in S(prev).words if x["s"] < prev["b"]][-3:] if prev else []   # 앞 클립 마지막 stt 단어 3개(끝에 다음 문장 첫말 '자' 가 붙는 일이 있음)
            G = [(w, u) for w in src.words if w["s"] < p - .05 and w["e"] > p - .3 and mine(w) for u in [edge_line(subs, c["T"], w["w"], prev_last=pl)] if u]
            if G and G[-1][0]["e"] - p < HEAD_E and FINAL(G[-1][0]["w"]) and norm(G[-1][0]["w"]) != "다":   # qc6: 홀로 선 '다' 는 부사('다 들어왔죠') — qc6 표본 오탐 4곳(S011·S123·S133·S181) 빠지고 참 1곳(S057) 잃음
                o = lag_at(src, p)
                for w, u in G:
                    R0, R1 = w["s"] + o, w["e"] + o
                    res.append(dict(T=round(u["T0"], 2), sec=c["sec"], text=u["text"], word=w["w"], kind="head", conf="추정", sev="medium", key=c["key"],
                                    p=round(p, 3), s=w["s"], e=w["e"], ep=round(w["e"] - p, 2), inn=round(speech(src, max(R0, p), R1), 2), out=round(speech(src, R0, min(R1, p)), 2)))
        for pw, w, nw in zip(src.words, src.words[1:], src.words[2:]):
            if not (p - .05 <= w["s"] < c["b"] - .12): continue
            a, b = norm(w["w"]), norm(pw["w"])
            if a and len(a) <= 2 and len(b) > len(a) and b.endswith(a) and 0 <= w["s"] - pw["e"] < .05 and FINAL(w["w"]):
                T = c["T"] + w["s"] - p
                # 줄 첫 두 토큰 = 되풀이 단어 + 그 다음 stt 단어 로 맞춤(긴 클립 안 잘라낸 곳(maps) 때문에 T 가 1~2초 어긋남, 12-19-19 '죠.')
                u = next((u for u in subs if len(u["text"].split()) > 1 and tok_eq(u["text"].split()[0], w["w"]) and tok_eq(u["text"].split()[1], nw["w"])
                          and c["T"] - 1 <= u["T0"] <= c["T"] + c["b"] - p + 1), None)
                if u: res.append(dict(T=round(u["T0"], 2), sec=c["sec"], text=u["text"], word=w["w"], kind="dup", conf="추정", sev="medium", key=c["key"],
                                      p=round(p, 3), s=w["s"], e=w["e"], ep=None, inn=None, out=None, prev=pw["w"]))
    return res


def report(res):
    L = [f"{ca.mmss(r['T'])}  {r['sec']:5} {r['kind']:7} {r['conf']} {r['sev']:6} '{r['word']}'  자막[{r['text']}]  stt {r['s']:.2f}-{r['e']:.2f} +{r['o']:.2f} → 소리 {r['R'][0]}-{r['R'][1]}, "
         f"클립 끝 {r['b']} (안 {r['inn']}s / 밖 {r['out']}s) 다음 {r['next']}" for r in res if r["kind"] not in ("ok", "head", "dup")]
    L += [f"{ca.mmss(r['T'])}  {r['sec']:5} {r['kind']:7} {r['conf']} {r['sev']:6} '{r['word']}'  자막[{r['text']}]  stt {r['s']:.2f}-{r['e']:.2f}, 클립 시작 {r['p']}"
          + (f" (stt 끝 − 시작 {r['ep']:+.2f}, 소리 안 {r['inn']}s / 앞 {r['out']}s)" if r["kind"] == "head" else f" (앞 단어 '{r.get('prev')}' 되풀이)") for r in res if r["kind"] in ("head", "dup")]
    n = {k: sum(r["kind"] == k for r in res) for k in ("ghost", "early", "partial", "head", "dup")}
    L.append(f"유령 {n['ghost']} (확정 {sum(r['kind'] == 'ghost' and r['conf'] == '확정' for r in res)}) · 조기 표시 {n['early']} · 끝 잘린 단어 {n['partial']}"
             f" · 시작 쪽 유령 {n['head']} · 받아쓰기 되풀이 {n['dup']}")
    return "\n".join(L)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="자막 유령 단어 검사 (원본 파형 + stt)")
    ap.add_argument("job"); ap.add_argument("--sys"); ap.add_argument("--json"); ap.add_argument("--all", action="store_true", help="판정 ok 인 끝 단어도 출력")
    ap.add_argument("--no-head", action="store_true", help="시작 쪽 유령(head·dup) 검사 끔")
    a = ap.parse_args(argv)
    clips, subs = from_jobs(a.job, a.sys)
    srcs = {}
    r = audit(clips, subs, srcs=srcs, everything=a.all, heard=load_heard(a.job))
    if not a.no_head: r += audit_head(clips, subs, srcs)
    if a.json: pathlib.Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(report(r))
    return r


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
