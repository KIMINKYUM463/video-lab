"""qcall — 렌더 전·후 검사 도구를 한 번에 돌려 하나의 보고서(md + json)로 묶는다. 읽기만 한다(도구 결과는 --out 아래에만 씀).

왜: 검사 도구가 6개(propsqc·cutaudit·ghostqc·subqc·overlapqc·transqc)로 나뉘어 있고 형식별 옵션이 달라
    (여행쇼핑 = overlapqc --sub-swap, 녹화 시연 많은 강의 = --max-rin 0.95, transqc 는 --job 으로 원본 대조 …) 매번 손으로 고르다 빠뜨린다.

입력: AI윙스랩 편집 job 폴더 <시스템>/jobs/<날짜> (build/<구간>/props.json, concat.txt, stt, heard.json, ../../catalog.json)
      --mp4 완성본(있으면 렌더 후 검사도 함)
단계
  렌더 전(props·원본): propsqc(원본 장표 프레임 포함) · cutaudit jobs · ghostqc · subqc(원본 하단 원고 자막 OCR, Windows 내장 OCR)
  렌더 후(--mp4): overlapqc(+형식 옵션) · transqc --job(원본 대조) · cutaudit --final(렌더 전 판정 + 완성본 어긋남) · 소리 LUFS/TP(engine/loudness.measure)
  --mp4 가 있으면 cutaudit 은 --final 모드 한 번만 돈다(렌더 전 판정을 포함).
  각 도구는 별도 프로세스(python analyze/<도구>.py)로 돌린다 → 하나가 죽어도 나머지는 돌고, 실패·stderr 끝부분을 보고서에 적는다.
  GPU 를 쓰는 단계는 없다(cutaudit --asr·vlab words 는 넣지 않음, 보고서에 '건너뜀'으로 적음).
형식 판별(--format auto): 클립 원본의 catalog group 길이 다수가 travel 이면 travel(여행쇼핑), 아니면 lecture.
  catalog 를 못 읽으면 테마 이름으로: k7~k11(탑승권·엽서·지도 핀·사진 앨범·호텔 키카드)·t10·t11(여행 오렌지·민트) = travel.
  (k1~k6 은 여행·농수산 둘 다 쓴 테마라 테마만으로는 못 가른다 — 2026-12-19-07~21-19 는 k1~k6 + travel 원본.)
형식별 설정(FORMATS): travel = overlapqc --sub-swap, 배지 후보(overlapqc·propsqc badge)는 info 로 내림(여행 3편 맞음 0/5),
                     propsqc card_small medium. lecture = overlapqc --max-rin 0.95, card_small info(강의 10개 중 맞음 0).
                     propsqc myth(오해 카드) 가림은 card_text 로 나와 card_text 와 같이 medium.
심각도: 도구 판정이 있으면 그대로(cutaudit·ghostqc), 없으면 도구 정밀도로 정함(SEV_MAP, docs/QC.md 표). info 는 보고서 맨 끝 표에만.
묶기: 후보 시각(t0)이 GAP(1.5초) 안에 이어지거나 같은 편집점(클립 키@원본 끝 초)을 가리키면 한 묶음. 묶음 심각도 = 최댓값.
      info 후보는 따로 묶는다(촘촘한 transqc C 등이 다리가 되어 먼 후보를 잇지 않게).
출력: <out>/qcall.md (심각도순: 시각·심각도·도구·무엇·고치는 법, 아래에 도구별 실행 상태·시간), <out>/qcall.json (groups, items, tools),
      <out>/tools/ 에 각 도구 원래 출력(json·log·overlapqc 후보 프레임 jpg).
      out 기본 = QCALL_OUT 환경 변수 > lab/../lab-work/qcall, 그 아래 <job 이름>. 영상 내용이 들어가므로 lab 안에 두지 않는다.
사용
  렌더 전:  python analyze/qcall.py <jobs>/<날짜>
  렌더 후:  python analyze/qcall.py <jobs>/<날짜> --mp4 <완성>/<날짜>_최종.mp4 [--format auto|lecture|travel] [--out DIR] [--jobs 2] [--skip subqc,ghostqc]
  자막 받아쓰기 대조: ... --asr [small]   (subqc 에 넘김, 렌더 후 heard.json 이 있을 때 의미 있음, CPU 약 5분 + CPU_ASR 잠금은 호출하는 쪽이 잡는다)
  다시 묶기만: python analyze/qcall.py <job> --mp4 ... --reuse   (tools/ 에 있는 결과 json 을 다시 읽음, 도구 재실행 안 함)
            (도구 상태·실행 초는 지난 qcall.json 에서 이어받음)
설정: --jobs 동시에 돌릴 도구 수(기본 2, PC 공유), --timeout 도구당 초(기본 3600). 진행 표시: 30초마다 실행 중 도구와 경과 시간.
적용 조건: AI윙스랩 편집 시스템 job(props.json 의 clips·subs·events). 원본 폴더가 없으면 cutaudit·ghostqc·transqc 원본 대조·subqc 가 실패하거나 비게 된다(보고서에 적힘).
테스트: python tests/test_qcall.py (가짜 job 으로 도구 실패 처리·형식 판별·묶기·심각도·정규화·--reuse)
검증(2026-12-29): 여행 12-28-19·강의 12-24 실제 실행 — 6개 도구 후보가 단독 실행과 빠짐 0·더함 0, 390초·553초(단독 차례 합 541·1200초). docs/QC.md 4절
"""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
AN = LAB / "analyze"
SECS = ("hook", "intro", "body", "outro")
GAP = 1.5          # 같은 묶음으로 볼 시각 차(초)
RANK = {"info": 0, "low": 1, "medium": 2, "high": 3}
TRAVEL_THEMES = {"k7", "k8", "k9", "k10", "k11", "t10", "t11"}   # 시스템/editor/src/wings/themes.tsx 이름에 여행·탑승권·엽서·핀·앨범·키카드
FORMATS = {
    # card_small(propsqc 작은 글줄 가림, 2026-12-29_propsqc_fonts.md 2차): 여행 20개 중 맞음 15·틀림 0, 강의 10개 중 맞음 0(녹화 화면 UI 글자)
    "travel": dict(overlap=["--sub-swap"], badge_sev="info", small_sev="medium"),
    "lecture": dict(overlap=["--max-rin", "0.95"], badge_sev="low", small_sev="info"),
}
# 도구 판정 등급이 없는 후보의 심각도 (근거: docs/QC.md '각 도구가 잡는 것' 표)
SEV_MAP = {
    ("propsqc", "logo"): "high", ("propsqc", "overflow"): "high", ("propsqc", "card_text"): "medium",
    ("propsqc", "crop_clip"): "low", ("propsqc", "crop_panel"): "low", ("propsqc", "badge"): "low", ("propsqc", "sub_text"): "info",
    ("overlapqc", "overlap"): "medium", ("overlapqc", "clip"): "low", ("overlapqc", "badge"): "low", ("overlapqc", "logo"): "low",
    ("transqc", "A"): "medium", ("transqc", "A2"): "low",           # B·C 는 오탐이 많아 info, S(원본 유래)는 info
    # subqc: 정밀도 측정 문서가 아직 없고 12-24 에서 장표 글자(OCR)를 원고로 읽은 num 오탐이 나와 medium 이 최고
    ("subqc", "num"): "medium", ("subqc", "num_fmt"): "low", ("subqc", "latin"): "low", ("subqc", "word"): "low", ("subqc", "ocr_like"): "low",
}
FIX = {
    ("propsqc", "logo"): "자막·카드 글자 상자를 로고 상자 밖으로(로고를 그 구간 숨기거나 글자 위치 올리기)",
    ("propsqc", "overflow"): "글자 크기를 floor(fs×줄폭/need) 이하로 줄이거나 문구를 줄이기",
    ("propsqc", "card_text"): "카드(외침)를 장표 글자 없는 자리·시각으로 옮기거나 그 장표 구간에서 빼기",
    ("propsqc", "card_small"): "카드가 작은 글자(단계 설명·표 행·캡션)를 덮음 → 카드를 그 글줄 밖으로 옮기거나 시각 옮기기",
    ("propsqc", "crop_clip"): "확대 창(crops) 가장자리를 글줄 밖으로 넓히거나 옮기기",
    ("propsqc", "crop_panel"): "확대 창 테두리 쪽 잘린 패널 확인(의도한 crop 이면 그대로)",
    ("propsqc", "badge"): "번호 배지와 제목 첫 글자 사이를 8px(960 기준) 이상 띄우기",
    ("propsqc", "sub_text"): "자막 상자가 장표 글자를 덮음(참고용) — 프레임 보고 판단",
    ("overlapqc", "overlap"): "후보 프레임(tools/…/overlapqc_frames) 확인 → 덮개(카드·배너·자막) 위치·시각 옮기기",
    ("overlapqc", "clip"): "글자가 화면·패널 끝에서 잘림 → 확대 비율 줄이거나 위치 옮기기",
    ("overlapqc", "badge"): "번호 배지가 첫 글자에 붙음 → 8px 이상 띄우기",
    ("overlapqc", "logo"): "로고와 자막이 닿음 → 자막 위치 옮기기",
    ("transqc", "*"): "그 프레임 범위의 전환(검은·빈 판·짧은 장면·튐)을 연속 프레임으로 보고 잘라내거나 전환을 바꾸기",
    ("subqc", "*"): "자막 줄을 원고 표기로 고치기",
}


def mmss(t):
    return "끝" if t is None else f"{int(t // 60)}:{t % 60:05.2f}"


# ---------- 형식 판별 ----------
def load_props(job):
    out = []
    for s in SECS:
        p = Path(job) / "build" / s / "props.json"
        if p.exists():
            out.append((s, json.loads(p.read_text(encoding="utf-8"))))
    return out


def detect_format(job):
    """(형식, 이유). catalog group 길이 다수 → 없으면 테마 이름."""
    props = load_props(job)
    themes = sorted({p.get("theme") for _, p in props if p.get("theme")})
    cp = Path(job).resolve().parents[1] / "catalog.json"
    groups = {}
    if cp.exists():
        try:
            cat = {c["key"]: c.get("group") for c in json.loads(cp.read_text(encoding="utf-8"))}
            for _, p in props:
                for c in p.get("clips", []):
                    g = cat.get(Path(c.get("src", "")).stem)
                    if g:
                        groups[g] = groups.get(g, 0) + float(c.get("dur", 0))
        except (ValueError, KeyError, TypeError):
            groups = {}
    if groups:
        g = max(groups, key=groups.get)
        return ("travel" if g == "travel" else "lecture"), f"원본 group 길이 {dict((k, round(v)) for k, v in groups.items())} → {g}"
    if themes:
        return ("travel" if set(themes) & TRAVEL_THEMES else "lecture"), f"catalog 없음, 테마 {themes}"
    return "lecture", "props·catalog 없음 → 기본 lecture"


# ---------- 도구 실행 ----------
def plan(job, mp4, fmt, out, skip=(), asr=None):
    """[(이름, 명령, 환경 덮어쓰기, 결과 json 경로)]"""
    py, T = sys.executable, out / "tools"
    job = Path(job)
    steps = [
        ("propsqc", [py, str(AN / "propsqc.py"), str(job)], {"PROPSQC_WORK": str(T)}, T / job.name / "propsqc.json"),
        ("cutaudit", [py, str(AN / "cutaudit.py"), "jobs", str(job), "--json", str(T / "cutaudit.json")] + (["--final", str(mp4)] if mp4 else []),
         {}, T / "cutaudit.json"),
        ("ghostqc", [py, str(AN / "ghostqc.py"), str(job), "--json", str(T / "ghostqc.json")], {}, T / "ghostqc.json"),
        ("subqc", [py, str(AN / "subqc.py"), str(job), "--work", str(T / "subqc"), "--json", str(T / "subqc.json")] + (["--asr", asr] if asr else []), {}, T / "subqc.json"),
    ]
    if mp4:
        mp4 = Path(mp4)
        steps += [
            ("overlapqc", [py, str(AN / "overlapqc.py"), str(mp4)] + FORMATS[fmt]["overlap"], {"OVERLAPQC_WORK": str(T)}, T / mp4.stem / "overlapqc.json"),
            ("transqc", [py, str(AN / "transqc.py"), str(mp4), "--work", str(T), "--json", str(T / "transqc.json"), "--job", str(job)], {}, T / "transqc.json"),
            ("loudness", None, {}, T / "loudness.json"),
        ]
    return [s for s in steps if s[0] not in skip]


def run_loudness(mp4, dst):
    sys.path.insert(0, str(LAB / "engine"))
    import loudness
    r = loudness.measure(mp4)
    dst.write_text(json.dumps(r), encoding="utf-8")
    return r


def run_step(step, mp4, timeout):
    name, cmd, env_add, res = step
    t0 = time.time()
    st = dict(tool=name, cmd=cmd and " ".join(cmd), status="ok", sec=None, error=None)
    log = res.parent / f"{name}.log" if name not in ("propsqc", "overlapqc") else res.parent.parent / f"{name}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    try:
        if cmd is None:
            run_loudness(mp4, res)
        else:
            if res.exists():
                res.unlink()   # 예전 결과를 이번 결과로 착각하지 않게
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", **env_add)
            p = subprocess.run(cmd, cwd=str(LAB), env=env, capture_output=True, timeout=timeout)
            out_txt = p.stdout.decode("utf-8", "replace"); err_txt = p.stderr.decode("utf-8", "replace")
            log.write_text(out_txt + "\n--- stderr ---\n" + err_txt, encoding="utf-8")
            if p.returncode != 0 or not res.exists():
                tail = [l.strip() for l in (err_txt.strip() or out_txt).splitlines() if l.strip() and not set(l.strip()) <= set("^~ ")]
                st.update(status="fail", error=f"종료코드 {p.returncode}" + ("" if res.exists() else ", 결과 json 없음") + " | " + " / ".join(tail[-2:])[-300:])
    except subprocess.TimeoutExpired:
        st.update(status="fail", error=f"{timeout}초 넘어 중단")
    except Exception as e:   # 도구 하나의 실패가 전체를 멈추지 않게
        st.update(status="fail", error=f"{type(e).__name__}: {e}")
    st["sec"] = round(time.time() - t0, 1)
    return st


def run_all(steps, mp4, jobs=2, timeout=3600, say=lambda m: print(m, flush=True)):
    sts, start = {}, time.time()
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        fut = {ex.submit(run_step, s, mp4, timeout): s[0] for s in steps}
        began, last = {}, time.time()
        while fut:
            done = [f for f in fut if f.done()]
            for f in done:
                n = fut.pop(f); sts[n] = f.result()
                say(f"[{len(sts)}/{len(steps)}] {n} {sts[n]['status']} {sts[n]['sec']}초" + (f" — {sts[n]['error'][:160]}" if sts[n]["error"] else ""))
            for f, n in fut.items():
                if f.running() and n not in began:
                    began[n] = time.time(); say(f"  시작: {n}")
            if fut:
                time.sleep(0.5)
                if time.time() - last >= 30:
                    last = time.time()
                    say(f"  … 실행 중 {', '.join(f'{n} {int(last - began[n])}초' for n in fut.values() if n in began)} (전체 {int(last - start)}초)")
    return [sts[s[0]] for s in steps]


# ---------- 정규화: 도구 결과 → 후보 [dict(t0, t1, tool, kind, sev, what, fix, edge)] ----------
def it(t0, t1, tool, kind, sev, what, fix, edge=None, raw_t=None):
    return dict(t0=None if t0 is None else round(float(t0), 2), t1=None if t1 is None else round(float(t1), 2), tool=tool, kind=kind,
                sev=sev, what=what, fix=fix, edge=edge, raw_t=raw_t)


def from_cutaudit(r):
    out = []
    for c in r.get("cuts", []):
        for side in ("out", "in"):
            j = c.get(side)
            if not j or j.get("sev", "ok") == "ok":
                continue
            if side == "out":
                key, x, word = c["out_key"], c["out_x"], "나감"
                num = f"lx{j.get('lx')} cut{j.get('cut')} chop{j.get('chop')} tail{j.get('tail')}"
                fx = f"앞 클립 {key} 원본 끝 {x} → {j['fix']}초" if j.get("fix") is not None else "자동 제안 없음(뒤로 말이 2초 넘게 이어짐) — 들어보고 자를 곳 정하기"
            else:
                key, x, word = c["in_key"], c["in_y"], "들어옴"
                num = f"ly{j.get('ly')} frag{j.get('frag')} lost{j.get('lost')}"
                fx = f"뒤 클립 {key} 원본 시작 {x} → {j['fix']}초" if j.get("fix") is not None else "자동 제안 없음 — 들어보고 정하기"
                if j.get("note"):
                    fx = j["note"]
            mode = {"out": {"A": "말끝 잘림", "B": "다음 말 조각 물고 나감"}, "in": {"A": "첫소리 잘림", "B": "앞말 조각", "C": "앞 문장 끝말로 시작"}}[side].get(j.get("mode"), j.get("mode"))
            out.append(it(c["T"], c["T"], "cutaudit", f"{word}{j.get('mode', '')}", j["sev"], f"[{c['sec']}] {word} {mode} {key}@{x} ({num})", fx,
                          edge=f"{key}@{round(float(x), 2)}" if side == "out" else None))
        h = c.get("head")
        if h and h.get("sev", "ok") != "ok":   # qc5: 들어옴 머리(M 첫 음절 잘림 · T 앞 단어 꼬리) — 도구 판정 그대로
            what = f"첫 음절 {h.get('lost')}초 잘림 '{h.get('word')}'" if h.get("mode") == "M" else f"앞 단어 꼬리 {h.get('blob')}초 + 쉼 {h.get('pause')}초로 시작 '{h.get('word') or '?'}'"
            out.append(it(c["T"], c["T"], "cutaudit", f"머리{h.get('mode', '')}", h["sev"], f"[{c['sec']}] 들어옴 {what} {c['in_key']}@{c['in_y']}",
                          f"뒤 클립 {c['in_key']} 원본 시작 {c['in_y']} → {h['fix']}초" if h.get("fix") is not None else "들어보고 정하기"))
        f = c.get("final") or {}
        if f.get("lag") not in (None, 0.0) and abs(f["lag"]) > .04:
            out.append(it(c["T"], c["T"], "cutaudit", "lag", "medium", f"완성본이 편집 목록과 {f['lag']:+.2f}초 어긋남(corr {f.get('corr')})",
                          "렌더가 편집 목록대로 나왔는지(소리 밀림) 확인 — 그 이음 앞뒤 클립 길이·프레임 반올림"))
    e = r.get("end") or {}
    if e.get("sev", "ok") != "ok":
        cuts = r.get("cuts") or []
        T = cuts[-1]["T"] + e["x"] - cuts[-1]["in_y"] if cuts else None
        out.append(it(T, T, "cutaudit", f"끝{e.get('mode', '')}", e["sev"], f"마지막 클립 끝 {e.get('key')}@{e.get('x')} 말이 이어짐",
                      f"마지막 클립 원본 끝 → {e['fix']}초" if e.get("fix") is not None else "자동 제안 없음 — 들어보고 정하기", edge=f"{e.get('key')}@{round(float(e['x']), 2)}"))
    return out


def from_ghostqc(r):
    out = []
    for g in r:
        if g.get("kind", "ok") == "ok":
            continue
        k = g["kind"]
        fx = {"ghost": f"자막 줄에서 '{g['word']}' 빼기 (또는 클립 {g['key']} 끝 {g.get('b')} → 단어 소리 끝 {g['R'][1] if g.get('R') else '?'} 까지 늘리기)",
              "early": f"다음 클립({g.get('next')})에서 들리는 말 — 자막을 다음 클립 시작으로 옮기기",
              "partial": "단어 끝이 잘림 — cutaudit 나감 제안대로 클립 끝을 늘리기",
              "head": f"클립 {g.get('key')} 시작 {g.get('p')} 앞에서 말한 '{g['word']}'(받아쓰기 끝 − 시작 {g.get('ep')}초) — 자막 줄에서 빼기(소리는 앞 클립 쪽)",
              "dup": f"받아쓰기 되풀이('{g.get('prev')}' 뒤 '{g['word']}') — 자막 줄 첫머리에서 빼기"}.get(k, "")
        out.append(it(g["T"], g["T"], "ghostqc", k, g.get("sev", "low"), f"[{g['sec']}] 자막 유령 단어 '{g['word']}' ({k}·{g.get('conf')}) 자막[{g.get('text')}]",
                      fx, edge=f"{g['key']}@{round(float(g['b']), 2)}" if g.get("b") is not None else None))
    return out


def from_propsqc(r, fmt):
    out = []
    for c in r.get("candidates", []):
        typ, d = c["type"], c.get("detail") or {}
        sev = SEV_MAP.get(("propsqc", typ), "low")
        if typ == "badge":
            sev = FORMATS[fmt]["badge_sev"]
        if typ == "card_small":
            sev = FORMATS[fmt]["small_sev"]
        txt = d.get("text")
        num = ", ".join(f"{k} {v}" for k, v in d.items() if k != "text" and not isinstance(v, (list, dict)))
        fx = FIX.get(("propsqc", typ), "")
        if typ == "overflow" and d.get("what") == "lines" and d.get("need") and d.get("fs"):
            fx = f"글자 크기 {d['fs']} → {int(d['fs'] * d['w'] / d['need'])} 이하 또는 문구 줄이기"
        out.append(it(c["t0"], c["t1"], "propsqc", typ, sev, f"[{c.get('part')}] {typ}" + (f" '{txt}'" if txt else "") + (f" ({num})" if num else ""), fx))
    return out


def from_overlapqc(r, fmt):
    out = []
    for c in r.get("candidates", []):
        typ = c["type"]
        sev = FORMATS[fmt]["badge_sev"] if typ == "badge" else SEV_MAP.get(("overlapqc", typ), "low")
        fr = f" 프레임 {Path(c['frame']).name}" if c.get("frame") else ""
        out.append(it(c["t0"], c["t1"], "overlapqc", typ, sev, f"{typ} score {c.get('score')} n {c.get('n')}{fr}", FIX.get(("overlapqc", typ), "")))
    return out


def from_transqc(r):
    out = []
    for c in r.get("candidates", []):
        sev = SEV_MAP.get(("transqc", c["tier"]), "info")
        org = f" origin={c.get('origin')}" if "origin" in c else ""
        out.append(it(c["t0"], c["t1"], "transqc", f"{c['tier']}:{c['type']}", sev, f"{c['type']} tier {c['tier']} f{c['f0']}-{c['f1']} ({c['n']}프레임){org}",
                      FIX[("transqc", "*")] if sev != "info" else "원본 유래이거나 오탐 많은 등급 — 참고"))
    return out


# subqc 원고 없는 검사(2026-12-29_subqc.md 2차)의 심각도·문구. 띠 대조(replace/extra/missing)는 kind 로 SEV_MAP 을 쓴다.
# lex·rule 22편 8/8 맞음, drop 22편 104 중 100 이 완성본 받아쓰기에 있음 → medium. asr·card 는 받아쓰기 둘의 일치라 low, 띄어쓰기만(lex_space) low.
SUBQC_TAG = {
    "lex": ("medium", "사전 표기와 다름: 자막 [{said}] → 사전 [{ref}]"),
    "lex_space": ("low", "띄어쓰기만 사전과 다름: 자막 [{said}] → 사전 [{ref}]"),
    "rule": ("medium", "표기 규칙('-엇-'·에요/예요·-구요·수 범위·줄 첫머리 조각): 자막 [{said}] → [{ref}]"),
    "drop": ("medium", "클립 첫 낱말이 자막에서 빠짐: [{ref}]"),
    "asr": ("low", "받아쓰기와 다름: 자막 [{said}] → 들은 말 [{ref}]"),
    "split": ("low", "한 낱말·수가 두 줄로 쪼개짐: [{said}]"),
    "asr_num": ("medium", "받아쓰기가 다른 수를 들음(계산·원본으로 확인): 자막 [{said}] → 들은 말 [{ref}]"),
    "asr_missing": ("low", "받아쓰기에만 있는 말(자막 누락): [{ref}]"),
    "asr_extra": ("low", "자막에만 있는 말(유령 단어일 수 있음): [{said}]"),
    "card": ("low", "카드 낱말과 다름: 자막 [{said}] → 카드 [{ref}]"),
    "screen": ("low", "장표 글자와 다름: 자막 [{said}] → 장표 [{ref}]"),
}


def from_subqc(r, form="travel"):
    out = []
    for c in r.get("cands", []):
        tag = c.get("tag")
        if tag in SUBQC_TAG:
            sev, fmt = SUBQC_TAG[tag]
            if form == "lecture" and tag == "asr":
                sev = "info"   # 강의 9편 asr 53 중 맞음 4: 받아쓰기 둘이 같이 틀린 말·다듬은 표현(subqc 3차). asr_missing·asr_extra·asr_num 은 그대로
            what = fmt.format(said=c.get("said") or "", ref=c.get("ref") or "")
        else:   # 원본에 박힌 원고 자막 띠 대조(replace/extra/missing)
            sev = SEV_MAP.get(("subqc", c.get("kind")), "low")
            what = f"원고 자막과 다름: 자막 [{c.get('said') or ''}] → 원고 [{c.get('ref')}]"
        if (c.get("unstable") or c.get("hidden")) and sev != "low":
            sev = "low"   # hidden: 자막이 shout·punch·qcard 아래 숨어 화면에 안 나옴(subqc 3차)
        out.append(it(c["t"], c["t"], "subqc", f"{tag}:{c.get('kind')}", sev, what + (" (OCR 불안정)" if c.get("unstable") else "") + (" (숨은 자막)" if c.get("hidden") else ""),
                      f"자막 줄 '{c.get('sub_text')}' → '{c.get('fix')}'"))
    return out


def from_loudness(r, target=-14.0, tp_max=-1.5):
    """완성본 납품 목표(presets/audio/deliver-remotion-14.json: −14 LUFS ±0.3, TP ≤ −1.5 dBTP)"""
    out, I, TP = [], r.get("integrated_lufs"), r.get("true_peak_dbtp")
    if I is not None and abs(I - target) > 0.3:
        out.append(it(None, None, "loudness", "lufs", "medium" if abs(I - target) > 1 else "low", f"통합 음량 {I} LUFS (목표 {target}±0.3)",
                      "engine/loudness.py 로 마스터링 사본(-14 LUFS)을 만들어 올리기"))
    if TP is not None and TP > tp_max:
        out.append(it(None, None, "loudness", "tp", "medium" if TP > -1.0 else "low", f"트루 피크 {TP} dBTP (상한 {tp_max})",
                      "리미터 천장을 −1.8 dBTP 로(4배 표본) 다시 마스터링"))
    return out


def collect(name, path, fmt):
    r = json.loads(Path(path).read_text(encoding="utf-8"))
    f = {"cutaudit": from_cutaudit, "ghostqc": from_ghostqc, "transqc": from_transqc, "subqc": lambda x: from_subqc(x, fmt), "loudness": from_loudness,
         "propsqc": lambda x: from_propsqc(x, fmt), "overlapqc": lambda x: from_overlapqc(x, fmt)}[name]
    return f(r), r


# ---------- 묶기 ----------
def group(items, gap=GAP):
    """t0 가 gap 안에 이어지거나 같은 편집점(edge)을 가리키는 후보를 한 묶음으로. 시각 없는 것(소리 전체)은 각자 한 묶음.
    info 후보는 따로 묶는다: 촘촘한 참고 후보(transqc C 등)가 다리가 되어 먼 후보끼리 이어 붙이지 않게."""
    if any(i["sev"] == "info" for i in items) and any(i["sev"] != "info" for i in items):
        res = _group([i for i in items if i["sev"] != "info"], gap) + _group([i for i in items if i["sev"] == "info"], gap)
        return sorted(res, key=lambda g: (-RANK[g["sev"]], g["t0"] if g["t0"] is not None else -1))
    return _group(items, gap)


def _group(items, gap):
    timed = sorted([i for i in items if i["t0"] is not None], key=lambda i: i["t0"])
    par = list(range(len(timed)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for k in range(1, len(timed)):
        if timed[k]["t0"] - timed[k - 1]["t0"] <= gap:
            par[find(k)] = find(k - 1)
    by_edge = {}
    for k, i in enumerate(timed):
        if i.get("edge"):
            if i["edge"] in by_edge:
                par[find(k)] = find(by_edge[i["edge"]])
            else:
                by_edge[i["edge"]] = k
    gs = {}
    for k, i in enumerate(timed):
        gs.setdefault(find(k), []).append(i)
    out = list(gs.values()) + [[i] for i in items if i["t0"] is None]
    res = []
    for g in out:
        g.sort(key=lambda i: (-RANK[i["sev"]], i["t0"] or 0))
        ts = [i["t0"] for i in g if i["t0"] is not None]
        res.append(dict(t0=min(ts) if ts else None, t1=max(i["t1"] for i in g if i["t1"] is not None) if ts else None,
                        sev=g[0]["sev"], tools=sorted({i["tool"] for i in g}), items=g))
    res.sort(key=lambda g: (-RANK[g["sev"]], g["t0"] if g["t0"] is not None else -1))
    return res


# ---------- 보고서 ----------
def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def report_md(job, mp4, fmt, why, sts, groups, skipped, total):
    L = [f"# 검사 보고서 — {Path(job).name}", "",
         f"- job: `{job}`", f"- 완성본: `{mp4}`" if mp4 else "- 완성본: 없음 (렌더 전 검사만)",
         f"- 형식: **{fmt}** ({why}) → overlapqc {' '.join(FORMATS[fmt]['overlap']) or '(기본)'}, 배지 후보 {FORMATS[fmt]['badge_sev']}, card_small {FORMATS[fmt]['small_sev']}",
         f"- 전체 {total:.0f}초. 건너뜀: {', '.join(skipped) or '없음'}. GPU 단계 없음(cutaudit --asr·Whisper 받아쓰기 안 함).", ""]
    n = {s: sum(g["sev"] == s for g in groups) for s in RANK}
    L += [f"묶음 {len(groups)}개: high {n['high']} · medium {n['medium']} · low {n['low']} · info {n['info']}. 여러 도구가 같이 잡은 묶음(info 제외) {sum(len(g['tools']) > 1 and g['sev'] != 'info' for g in groups)}개.",
          "후보는 도구가 낸 것이고 사람이 프레임·소리로 확정한다. 듣지 않은 소리 판정은 측정값이다.", "",
          "## 도구 실행", "", "| 도구 | 상태 | 초 | 후보 | 비고 |", "|---|---|---|---|---|"]
    for s in sts:
        L.append(f"| {s['tool']} | {s['status']} | {s['sec']} | {s.get('n', '')} | {esc(s.get('error') or s.get('note') or '')} |")
    L += ["", "## 후보 (심각도순)", "", "| 시각 | 심각도 | 도구 | 무엇 | 고치는 법 |", "|---|---|---|---|---|"]
    for g in groups:
        if g["sev"] == "info":
            continue
        tm = mmss(g["t0"]) + (f"~{mmss(g['t1'])}" if g["t1"] is not None and g["t1"] - g["t0"] >= 1 else "")
        for k, i in enumerate(g["items"]):
            L.append(f"| {tm if k == 0 else '〃'} | {i['sev']} | {i['tool']} | {esc(i['what'])} | {esc(i['fix'])} |")
    info = [i for g in groups for i in g["items"] if g["sev"] == "info"]
    L += ["", f"## 참고(info) {len(info)}개", "", "<details><summary>펼치기</summary>", "", "| 시각 | 도구 | 무엇 |", "|---|---|---|"]
    L += [f"| {mmss(i['t0'])} | {i['tool']} | {esc(i['what'])} |" for i in info]
    L += ["", "</details>", ""]
    return "\n".join(L)


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="렌더 전·후 검사 한 번에")
    ap.add_argument("job"); ap.add_argument("--mp4"); ap.add_argument("--format", default="auto", choices=["auto", "lecture", "travel"])
    ap.add_argument("--out"); ap.add_argument("--jobs", type=int, default=2); ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--asr", nargs="?", const="small", help="subqc 에 --asr [모델] 을 넘김(기본 끔). CPU faster-whisper small, 편당 약 5분. "
                    "job 의 heard.json(완성본 받아쓰기)이 있어야 받아쓰기 둘의 투표로 asr 후보가 나오므로 렌더 후에만 의미 있음(렌더 전엔 card 만 더함)")
    ap.add_argument("--skip", default="", help="건너뛸 도구 이름(쉼표)"); ap.add_argument("--reuse", action="store_true", help="tools/ 결과를 다시 읽기만")
    a = ap.parse_args(argv)
    job = Path(a.job).resolve()
    if not job.is_dir():
        sys.exit(f"job 폴더가 없음: {job}")
    if a.mp4 and not Path(a.mp4).is_file():
        sys.exit(f"완성본이 없음: {a.mp4}")
    out = Path(a.out) if a.out else Path(os.environ.get("QCALL_OUT") or (LAB.parent / "lab-work" / "qcall")) / job.name
    (out / "tools").mkdir(parents=True, exist_ok=True)
    fmt, why = detect_format(job)
    if a.format != "auto":
        fmt, why = a.format, f"--format {a.format} (자동 판별은 {fmt}: {why})"
    skip = [x for x in a.skip.split(",") if x]
    steps = plan(job, a.mp4, fmt, out, skip, a.asr)
    print(f"qcall {job.name} 형식 {fmt} ({why}), 도구 {len(steps)}개: {', '.join(s[0] for s in steps)}")
    t0 = time.time()
    if a.reuse:   # 지난 실행의 상태·초는 qcall.json 에서 이어받는다
        old = {s["tool"]: s for s in json.loads((out / "qcall.json").read_text(encoding="utf-8"))["tools"]} if (out / "qcall.json").exists() else {}
        sts = [old.get(s[0]) or dict(tool=s[0], cmd=s[1] and " ".join(s[1]), status="ok", sec=None, error=None) for s in steps]
        for st, s in zip(sts, steps):
            if not s[3].exists():
                st.update(status="fail", error=st.get("error") or "재사용할 결과 없음")
    else:
        sts = run_all(steps, a.mp4, a.jobs, a.timeout)
    items = []
    for st, s in zip(sts, steps):
        if st["status"] != "ok":
            continue
        try:
            its, raw = collect(s[0], s[3], fmt)
        except Exception as e:   # 결과 형식이 바뀐 도구도 나머지를 막지 않게
            st.update(status="fail", error=f"결과 읽기 실패 {type(e).__name__}: {e}"); continue
        st["n"] = len(its)
        if s[0] == "subqc":
            c, n = raw.get("covered") or 0, raw.get("n_subs") or 0
            # 10% 미만이면 원본에 박힌 원고 자막이 없는 편(장표 위주)이라 실패처럼 읽히지 않게
            st["note"] = (f"원본 원고 자막 대조 {c}/{n} 줄" if n and c >= 0.1 * n
                          else f"원본에 원고 자막 없음(띠 대조 생략, {c}/{n} 줄)")
        if s[0] == "loudness":
            st["note"] = f"{raw.get('integrated_lufs')} LUFS, TP {raw.get('true_peak_dbtp')}, LRA {raw.get('lra_lu')}"
        items += its
    groups = group(items)
    total = time.time() - t0
    if a.reuse and (out / "qcall.json").exists():
        total = json.loads((out / "qcall.json").read_text(encoding="utf-8")).get("sec") or total   # 다시 묶기만 한 시간이 아니라 도구를 돌린 시간
    skipped = skip + ([] if a.mp4 else ["렌더 후 검사(--mp4 없음)"])
    md = report_md(job, a.mp4, fmt, why, sts, groups, skipped, total)
    (out / "qcall.md").write_text(md, encoding="utf-8")
    (out / "qcall.json").write_text(json.dumps(dict(job=str(job), mp4=a.mp4, format=fmt, why=why, sec=round(total, 1), tools=sts, groups=groups),
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    n = {s: sum(g["sev"] == s for g in groups) for s in RANK}
    print(f"묶음 {len(groups)} (high {n['high']}, medium {n['medium']}, low {n['low']}, info {n['info']}), 실패 {[s['tool'] for s in sts if s['status'] != 'ok']}, {total:.0f}초 → {out / 'qcall.md'}")
    return dict(format=fmt, tools=sts, groups=groups, out=out)


if __name__ == "__main__":
    main()
