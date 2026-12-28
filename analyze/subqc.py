"""subqc — 완성본 자막(props.json subs)을 같은 시각 원본 영상 하단에 박힌 원고 자막(원본 프레임 OCR)과 대조해 다른 단어를 낸다.

왜: 강의 원본에 정답 원고 자막이 박혀 있는데 완성본 자막은 받아쓰기(Whisper) 표기를 그대로 써서 오기(동음이의·숫자 표기·고유명사)와
    클립 경계 단어 누락이 남는다. 사람이 원본 자막 crop 과 1:1 로 대조하던 일을 후보 목록으로 줄인다.
방법
  1. job(concat.txt + build/<구간>/props.json)의 subs 를 완성본 시각으로 펴고, transqc.load_job 의 segs(완성본 프레임 -> 원본 파일·초,
     b-roll 이 덮으면 b-roll 원본)로 자막마다 0.4초 간격 원본 프레임을 찾는다(원고 자막 한 문장이 1~3초라 두 장으로는 문장을 놓쳤다).
  2. 원본 아래 띠(y>=BAND_Y=900)를 PNG 로 뽑아 Windows 내장 OCR(analyze/ocr_win.ps1, 설치·외부 전송 없음)로 세 번 읽는다
     (원본 / 2배 / 2배 이진화). 띠에서 가운데 정렬된 가장 아래 큰 글자 행만 원고로 쓴다(장표 각주·띠 위에 걸린 장표 글자 제외).
  3. 시간순 원고 문장(같은 문장의 다른 읽기는 다수결)과 자막을, 원고가 보이는 연속 자막 묶음(run)마다 글자 단위로 정렬한다.
     띄어쓰기·문장부호·대소문자·숫자 쉼표는 지우고, 'AI'는 OCR 이 읽는 '시'로 맞춰 비교한다.
  4. 다른 곳: replace=오기, extra=자막에만 있는 말, missing=원고에만 있는 말(완성본 받아쓰기 heard.json 앞뒤 2초에 그 말이 있을 때만 —
     없으면 편집이 자른 말). run 앞뒤의 넘침은 버린다. 세 읽기 모두에서 나온 후보만 남긴다(한 읽기 오독 거르기).
     종류(정렬 순): num(수 값이 다름) > num_fmt(값 같고 표기만: 천 원/1,000원, 3개/세 개) > latin > word > ocr_like(한 음절이
     OCR 이 잘 틀리는 자모 쌍 하나로만 다름: ㅋ/ㄱ 등 — 12-29 실측 7개 전부 OCR 오독). 고칠 문구 = 자막 줄에서 다른 어절만 원고 어절로 바꾼 것.
  --screen: 원고 자막이 없는 줄을 근처(±15초) 원본 장표 OCR·편집 카드 글자와 대조(자모 1~2개 차이, 조사만 다른 것 제외). 정밀도 낮음.
출력: <work>/subqc.json {cands[], refs, covered} + 화면 표. --sheet 면 <work>/sheet/cands_NN.jpg(원본 띠 | 자막 | 원고). 캐시: <work>/band/, frame/.
사용: python analyze/subqc.py JOB --work DIR [--sheet] [--screen]
      JOB 예: D:/AI윙스랩_새소스/시스템/jobs/<날짜> (원본 폴더는 transqc 와 같음: 기본 <시스템>/../원본, TRANSQC_SRC_ROOT)
성능(2026-12-29, research/findings/2026-12-29_subqc.md): 원고 자막이 박힌 편에서 검수 직원이 찾은 자막 오기 14 중 12(대소문자 2 는
      일부러 안 봄), 후보 30 중 틀린 후보 8(7 은 ocr_like 로 맨 뒤). 원고 자막이 없는 원본에서는 대조 0~1%.
한계: 원본에 박힌 원고 자막이 없는 구간(장표만, 서론·결론 카메라)은 대조하지 못한다(covered 비율 출력). 후보이며 사람이 시트로 확정.
테스트: python tests/test_subqc.py
"""
import argparse, difflib, json, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transqc import load_job

BAND_Y = 900
OCR_PS = Path(__file__).resolve().parent / "ocr_win.ps1"
PUNCT = re.compile(r"[\s\.,\?!~·…\"'“”‘’:;\-–—()\[\]<>「」『』]")
NATIVE_V = dict(한=1, 두=2, 세=3, 네=4, 다섯=5, 여섯=6, 일곱=7, 여덟=8, 아홉=9, 열=10)
NATIVE = re.compile(r"(?<![가-힣0-9])(한|두|세|네|다섯|여섯|일곱|여덟|아홉|열)(?= )")   # 띄어 쓴 고유어 수('네 개', '열 편')
UNIT = {"십": 10, "백": 100, "천": 1000, "만": 10 ** 4, "억": 10 ** 8}


def norm(s):
    """비교용 글자 열과 원문 위치: 공백·문장부호 삭제, 소문자, 숫자 사이 쉼표 삭제(쉼표는 PUNCT 라 이미 빠짐)."""
    out, pos, i = [], [], 0
    while i < len(s):
        ch = s[i]
        if s[i:i + 2].lower() == "ai" and not re.match(r"[A-Za-z]", s[i + 2:i + 3] or " ") and not re.match(r"[A-Za-z]", s[i - 1:i] or " "):
            out.append("시"); pos.append(i); i += 2   # shortcut: Windows 한국어 OCR 은 'AI' 를 '시' 로 읽는다. 영어 OCR 팩이 깔리면 그쪽으로 확인
            continue
        if not PUNCT.match(ch):
            out.append(ch.lower()); pos.append(i)
        i += 1
    return "".join(out), pos


def num_values(s):
    """문자열 안의 수 표현 값 목록. '1만 2천3백'->12300, '2,300'->2300, 어절 첫 글자 '천 원'->1000. 한글 뒤에 붙은 단위('하루만', '수십')는 수가 아니다."""
    s = NATIVE.sub(lambda m: str(NATIVE_V[m.group(1)]), s.replace(",", ""))
    vals, i = [], 0
    while i < len(s):
        ch = s[i]
        start = ch.isdigit() or (ch in "백천만억" and (i == 0 or not re.match(r"[가-힣]", s[i - 1])))
        if not start:
            i += 1; continue
        total = sec = 0; n = None; j = i
        while j < len(s):
            c = s[j]
            if c.isdigit():
                k = j + re.match(r"\d+(?:\.\d+)?", s[j:]).end()   # '2026.5.8' 같은 날짜는 2026.5 와 8 로 끊긴다
                n = float(s[j:k]); j = k
            elif c in UNIT and (n is not None or j == i or s[j - 1] in UNIT or s[j - 1] == " "):
                u = UNIT[c]
                if u >= 10 ** 4:
                    total += (sec + (n if n is not None else (0 if sec else 1))) * u; sec = 0
                else:
                    sec += (n if n is not None else 1) * u
                n = None; j += 1
            elif c == " " and j + 1 < len(s) and s[j + 1].isdigit() and j > 0 and s[j - 1] in "만억":
                j += 1   # '1만 2천' 처럼 만·억 뒤 띄어쓴 수는 이어진다
            else:
                break
        vals.append(total + sec + (n or 0)); i = max(j, i + 1)
    return vals


def kind_of(a, b, wa=None, wb=None):
    """a, b: 다른 어절(자막, 원고). wa, wb: 앞뒤 한 어절 넓힌 것(수 값 비교용, 없으면 a, b)."""
    wa, wb = (a if wa is None else wa), (b if wb is None else wb)
    if re.search(r"\d", a + b) or num_values(a) or num_values(b):
        return "num_fmt" if num_values(wa) == num_values(wb) else "num"
    if re.search(r"[A-Za-z]", a + b):
        return "latin"
    if ocr_like(a, b):
        return "ocr_like"
    return "word"


# 같은 자리 한 음절이 이 자모 쌍으로만 다르면 Windows 한국어 OCR 이 자주 내는 오독 모양(12-29 실측 오독: 초성 ㅋ->ㄱ·ㅊ->ㅈ·ㅁ->ㅇ,
# 중성 ㅓ->ㅕ·ㅗ->ㅡ·ㅗ->ㅓ, 받침 ㅂ->ㅁ). 같은 편의 받아쓰기 오기(초성 ㄴ-ㄹ, 중성 ㅕ-ㅛ·ㅔ-ㅐ, 받침 ㄷ-ㄱ·ㅈ-ㅌ)는 이 쌍에 없다.
OCR_PAIRS = {frozenset(p) for p in [("ㅋ", "ㄱ"), ("ㅊ", "ㅈ"), ("ㅓ", "ㅕ"), ("ㅗ", "ㅡ"), ("ㅁ", "ㅇ"), ("ㅂ", "ㅁ"), ("ㅞ", "ㅝ"), ("ㅝ", "ㅓ"), ("ㅗ", "ㅓ")]}
CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"; JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]


def jamo(ch):
    k = ord(ch) - 0xAC00
    return (CHO[k // 588], JUNG[k % 588 // 28], JONG[k % 28]) if 0 <= k < 11172 else (ch, "", "")


def ocr_like(a, b):
    """정규화한 두 어절이 같은 길이이고, 다른 음절이 하나이며 그 음절이 OCR 오독 자모 쌍 하나로만 다른가."""
    a, b = norm(a)[0], norm(b)[0]
    if len(a) != len(b) or not a:
        return False
    diff = [(x, y) for x, y in zip(a, b) if x != y]
    if len(diff) != 1:
        return False
    d = [(p, q) for p, q in zip(jamo(diff[0][0]), jamo(diff[0][1])) if p != q]
    return len(d) == 1 and frozenset(d[0]) in OCR_PAIRS


def words_span(s, i0, i1):
    """원문 s 의 [i0,i1) 을 어절(공백 단위) 경계로 넓힌 (시작, 끝)."""
    a = s.rfind(" ", 0, i0) + 1
    b = s.find(" ", i1); b = len(s) if b < 0 else b
    return a, b


def load_subs(job, fps=30.0):
    """완성본 시각의 자막 [{i, t0, t1, text, sec}] (구간 오프셋 = 앞 구간 durationInFrames 합)."""
    job = Path(job); off = 0; subs = []
    names = [Path(l.split("'")[1]).stem for l in (job / "concat.txt").read_text(encoding="utf-8").splitlines() if "'" in l]
    for nm in names:
        p = json.loads((job / "build" / nm / "props.json").read_text(encoding="utf-8"))
        for u in p["subs"]:
            subs.append(dict(i=len(subs), t0=round(off / fps + u["t0"], 3), t1=round(off / fps + u["t1"], 3), text=u["text"], sec=nm))
        off += p["durationInFrames"]
    return subs


STEP = 0.4   # 원본 자막은 한 문장이 1~3초라 자막 한 줄 안에서도 바뀐다(0.15~0.3초 간격 두 장으로는 문장을 놓쳤다)


def pieces(segs, t0, t1, fps=30.0):
    """완성본 t0~t1 을 원본 구간별로 쪼갠 [(원본 경로, 원본 시작 초, 길이)]."""
    f0, f1 = int(round(t0 * fps)), int(round(t1 * fps))
    out = []
    for a, b, path, ss in segs:
        x0, x1 = max(a, f0), min(b, f1)
        if x1 - x0 >= 3:
            out.append((path, ss + (x0 - a) / fps, (x1 - x0) / fps))
    return out


def extract_bands(subs, segs, band_dir, band_y=BAND_Y, fps=30.0):
    """자막마다 원본 띠 PNG 를 STEP 초 간격으로 뽑는다(앞뒤 0.1초 뺌, 짧은 자막은 가운데 한 장; 있으면 건너뜀).
    반환: {png 이름: 자막 i}."""
    band_dir.mkdir(parents=True, exist_ok=True); m = {}
    done = band_dir / "bands.json"   # 뽑기 끝난 표(자막 줄 끝에서 ffmpeg 가 n 장보다 적게 내도 다시 뽑지 않게)
    if done.exists():
        return json.loads(done.read_text(encoding="utf-8"))
    for u in subs:
        k = 0
        for path, s0, dur in pieces(segs, u["t0"], u["t1"], fps):
            if dur > 0.3:
                s0, dur = s0 + 0.1, dur - 0.2
            n = max(1, int(dur / STEP) + 1)
            names = [f"s{u['i']:04d}_{k + j:02d}.png" for j in range(n)]
            if not all((band_dir / x).exists() for x in names):
                step = dur / (n - 1) if n > 1 else 0
                ss = s0 if n > 1 else s0 + dur / 2
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.3f}", "-i", str(path), "-t", f"{max(dur, 0.05) + 0.05:.3f}",
                                "-vf", f"fps={1 / max(step, 0.034):.4f}:round=up,crop=iw:ih-{band_y}:0:{band_y}",
                                "-frames:v", str(n), "-start_number", str(k), str(band_dir / f"s{u['i']:04d}_%02d.png")], check=True)
            m.update({x: u["i"] for x in names if (band_dir / x).exists()})
            k += n
    done.write_text(json.dumps(m), encoding="utf-8")
    return m


VARIANTS = ("bin", "x2", "raw")   # 첫째가 고칠 문구에 쓰는 읽기. 세 읽기가 모두 자막과 다를 때만 후보(OCR 오독 거르기)


def make_variants(band_dir, names):
    """띠 PNG 의 OCR 용 변형: x2 = 2배 흑백, bin = 2배 + 밝은 글자(>150)를 검정으로 뒤집은 이진화. raw = 원본."""
    from PIL import Image
    dirs = {"raw": band_dir}
    for v in ("x2", "bin"):
        d = band_dir / v; d.mkdir(exist_ok=True); dirs[v] = d
        for n in names:
            out = d / n
            if out.exists():
                continue
            im = Image.open(band_dir / n).convert("L")
            if v == "bin":
                im = im.point(lambda x: 0 if x > 150 else 255)
            im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(out)
    return dirs


def run_ocr(band_dir):
    out = band_dir / "ocr.jsonl"
    pngs = sorted(band_dir.glob("*.png"))
    if not out.exists() or out.stat().st_mtime < max(p.stat().st_mtime for p in pngs):
        r = subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(OCR_PS), str(band_dir), "ko"], capture_output=True)
        if r.returncode:
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-500:])
        out.write_bytes(r.stdout)
    res = {}
    for l in out.read_text(encoding="utf-8-sig").splitlines():
        l = l.strip()
        if l.startswith("{"):
            d = json.loads(l); res[d["file"]] = d
    return res


def ocr_text(d, min_h=18, width=1920, center_tol=0.04):
    """띠 OCR 결과에서 원고 자막 한 줄만 고른다: 세로로 겹치는 줄을 한 행으로 묶어 왼쪽부터 잇고(Windows OCR 은 한 행을 둘로 쪼개
    순서를 바꿔 내기도 한다), 글자 높이가 가장 큰 행의 0.6배 이상인 행 중 가장 아래 행을 쓴다(띠 위쪽에 걸린 장표 글자·작은 각주 제외)."""
    if not d:
        return ""
    ls = d.get("lines") or []
    if isinstance(ls, dict):
        ls = [ls]
    rows = []
    for l in sorted((l for l in ls if l["y1"] - l["y0"] >= min_h), key=lambda l: l["y0"]):
        r = next((r for r in rows if min(r["y1"], l["y1"]) - max(r["y0"], l["y0"]) > 0.4 * (l["y1"] - l["y0"])), None)
        if r is None:
            rows.append(dict(y0=l["y0"], y1=l["y1"], ls=[l]))
        else:
            r["ls"].append(l); r["y0"] = min(r["y0"], l["y0"]); r["y1"] = max(r["y1"], l["y1"])
    # 원고 자막은 가운데 정렬: 행 가운데가 화면 가운데서 폭의 4% 넘게 벗어나면(왼쪽 정렬 장표 각주 '출처: ...') 뺀다
    rows = [r for r in rows if abs((min(l["x0"] for l in r["ls"]) + max(l["x1"] for l in r["ls"])) / 2 - width / 2) <= center_tol * width]
    if not rows:
        return ""
    hmax = max(r["y1"] - r["y0"] for r in rows)
    r = max((r for r in rows if r["y1"] - r["y0"] >= 0.6 * hmax), key=lambda r: r["y0"])
    return " ".join(l["text"] for l in sorted(r["ls"], key=lambda l: l["x0"])).strip()


def build_refs(subs, m, ocr, scale=1):
    """자막별 원본 자막 읽기 -> 시간순 원고 문장 목록 refs [{text, t0, t1, subs:set}] (연속 같은 문장은 합침)."""
    reads = {}
    for name, i in sorted(m.items()):
        txt = ocr_text(ocr.get(name), 18 * scale, 1920 * scale)   # shortcut: 원본 폭 1920 가정(catalog 의 travel 원본 전부 1920). 다른 폭이면 PNG 폭을 읽을 것
        reads.setdefault(i, []).append(txt)
    refs = []
    for u in subs:
        rs = [r for r in reads.get(u["i"], []) if len(norm(r)[0]) >= 2]
        u["ocr"] = rs
        ns = [norm(r)[0] for r in rs]   # 같은 문장(80% 이상 같음)을 다르게 읽은 장이 있으면 OCR 이 흔들린 자막
        u["ocr_unstable"] = any(x != y and difflib.SequenceMatcher(None, x, y).ratio() > 0.8 for x, y in zip(ns, ns[1:]))
        for r in rs:
            n = norm(r)[0]
            # 최근 3 문장 중 70% 넘게 같은 것이 있으면 같은 문장의 다른 읽기(한 장만 받침이 빠지는 식으로 흔들림)
            hit = next((x for x in refs[-3:][::-1] if difflib.SequenceMatcher(None, norm(x["text"])[0], n, autojunk=False).ratio() > 0.7), None)
            if hit is not None:
                hit["subs"].add(u["i"]); hit["t1"] = u["t1"]; hit["reads"][r] = hit["reads"].get(r, 0) + 1
                hit["text"] = max(hit["reads"], key=lambda x: (hit["reads"][x], len(x)))   # 가장 많이 나온 읽기
                continue
            refs.append(dict(text=r, t0=u["t0"], t1=u["t1"], subs={u["i"]}, reads={r: 1}))
    return refs


def runs_of(subs, refs, min_sim=0.35):
    """원본 자막이 보이는 연속 자막 묶음 -> [(자막 목록, 원고 문장 목록)]. 자막 하나의 글자가 그 자막 시각 원고와 min_sim 미만으로 겹치면
    (장표 각주·시연 화면 글자만 읽힌 경우) 그 자막은 대조하지 않는다."""
    by_sub = {}
    for k, r in enumerate(refs):
        for i in r["subs"]:
            by_sub.setdefault(i, []).append(k)
    ok = []
    for u in subs:
        ks = by_sub.get(u["i"], [])
        s = norm(u["text"])[0]
        ref = "".join(norm(refs[k]["text"])[0] for k in ks)
        blocks = lambda a, b: sum(x.size for x in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
        hit = blocks(s, ref)
        # 자막 글자의 min_sim 이상이 원고에 있고, 원고 문장 하나라도 0.2 이상이 자막과 겹쳐야 한다(긴 장표 각주가 짧은 자막 글자를 우연히 다 품는 것 막기)
        own = max((blocks(s, n) / max(len(n), 1) for n in (norm(refs[k]["text"])[0] for k in ks)), default=0)
        u["cover"] = bool(ks) and len(s) > 0 and hit / len(s) >= min_sim and own >= 0.2
        ok.append(u["cover"])
    out, cur = [], []
    for u, o in zip(subs, ok):
        if o:
            cur.append(u)
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    res = []
    for g in out:
        ks = sorted({k for u in g for k in by_sub.get(u["i"], [])})
        res.append((g, [refs[k] for k in ks]))
    return res


def heard_has(heard, t0, t1, txt):
    """완성본 받아쓰기 t0~t1 안에 txt(정규화)가 거의 그대로(80%) 있나."""
    h = norm("".join(w["w"] for w in heard if t0 <= (w["s"] + w["e"]) / 2 <= t1))[0]
    n = norm(txt)[0]
    if not n:
        return False
    m = difflib.SequenceMatcher(None, h, n, autojunk=False)
    return max((b.size for b in m.get_matching_blocks()), default=0) >= max(1, 0.8 * len(n))


def widen(s, a, b):
    """어절 범위 [a,b) 를 앞뒤 한 어절씩 넓힌다(숫자 값 비교용: '하루만 2,300원' 과 '하루 1만 2천3백 원' 처럼 수가 어절을 넘는다)."""
    return words_span(s, max(a - 2, 0), min(b + 1, len(s)))


def merge_ops(ops, sown, gap=2):
    """같은 자막 줄 안에서 다른 곳 사이 같은 글자가 gap 개 이하면 한 replace 로 합친다
    ('하루만 2,300' vs '하루 1만 2천3백': insert '1', equal '만2', insert '천', ... -> replace 하나)."""
    out = []
    line = lambda i: sown[min(i, len(sown) - 1)]
    n = len(sown)
    for op in ops:
        if op[1] == op[2] and op[1] in (0, n):   # run 앞뒤 원고 넘침은 합치지 않는다(compare 가 버림)
            out.append(op); continue
        if out and op[0] != "equal" and len(out) >= 2 and out[-1][0] == "equal" and out[-1][2] - out[-1][1] <= gap and out[-2][0] != "equal" \
                and line(out[-2][1]) == line(op[1]):
            out.pop(); p = out.pop()
            out.append(("replace", p[1], op[2], p[3], op[4]))
        elif out and op[0] != "equal" and out[-1][0] != "equal" and not (out[-1][1] == out[-1][2] and out[-1][1] == 0):
            p = out.pop(); out.append(("replace", p[1], op[2], p[3], op[4]))
        else:
            out.append(op)
    return [("delete" if i1 < i2 and j1 == j2 else "insert" if i1 == i2 else t, i1, i2, j1, j2) if t == "replace" else (t, i1, i2, j1, j2)
            for t, i1, i2, j1, j2 in out]


def compare(subs, refs, heard=None, pad=2.0):
    """run 마다 자막 글자열과 원고 글자열을 정렬해 후보를 낸다.
    후보: t, sub(자막 번호), tag(replace/extra/missing), kind(num/num_fmt/latin/word/ocr_like), said(자막 어절), ref(원고 어절),
    fix(그 자막 줄에서 다른 어절만 원고 어절로 바꾼 것), span(자막 원문 어절 범위)."""
    cands = []
    for g, rs in runs_of(subs, refs):
        S, spos, sown = "", [], []   # 자막 글자열, 글자 -> 자막 i, 원문 위치
        for u in g:
            n, p = norm(u["text"]); S += n; spos += p; sown += [u["i"]] * len(n)
        R, rpos, rown = "", [], []
        for k, r in enumerate(rs):
            n, p = norm(r["text"]); R += n; rpos += p; rown += [k] * len(n)
        sm = difflib.SequenceMatcher(None, S, R, autojunk=False)
        ops = merge_ops(sm.get_opcodes(), sown)
        s2r = {i1 + d: j1 + d for tag, i1, i2, j1, j2 in ops if tag == "equal" for d in range(i2 - i1)}

        def ref_words(js, wide=False):
            """원고 글자 위치들 -> 원고 문장별 어절 범위 원문을 이은 것."""
            parts = []
            for k in sorted({rown[j] for j in js}):
                jj = [j for j in js if rown[j] == k]; t = rs[k]["text"]
                x, y = words_span(t, rpos[jj[0]], rpos[jj[-1]] + 1)
                if wide:
                    x, y = widen(t, x, y)
                parts.append(t[x:y].strip(".,?!"))
            return " ".join(parts)

        def edit(i, xs, js):
            """자막 i 의 글자들 xs(S 위치)를 어절로 넓히고, 그 어절의 같은 글자 + 바뀐 원고 글자 js 를 원고 어절로 -> (a, b, 새 어절, 넓힌 원고)."""
            t = subs[i]["text"]
            a, b = words_span(t, min(spos[x] for x in xs), max(spos[x] for x in xs) + 1)
            inw = [x for x in range(len(S)) if sown[x] == i and a <= spos[x] < b]
            jj = sorted(set(js) | {s2r[x] for x in inw if x in s2r})
            return a, b, (ref_words(jj) if jj else ""), (ref_words(jj, wide=True) if jj else "")

        def add(i, tag, xs, js, said_ops, at=None):
            u = subs[i]; t = u["text"]
            if at is not None:   # 어절 사이에 빠진 말: 앞뒤 어절은 건드리지 않고 끼워 넣는다
                new = ref_words(js); a = b = at; wide = new
                fix = re.sub(r"\s+", " ", t[:at] + " " + new + " " + t[at:]).strip()
            else:
                a, b, new, wide = edit(i, xs, js)
                if re.search(r"(?i)ai", t[a:b]):   # shortcut: OCR 의 '시'(=AI 오독)를 자막의 AI 로 되돌림. 영어 OCR 팩이 있으면 불필요
                    new = re.sub(r"(?<![가-힣])시(?=[로에의는를가도과와 ]|$)", "AI", new)
                fix = re.sub(r"\s+", " ", t[:a] + new + t[b:]).strip()
            if norm(fix)[0] == norm(t)[0]:
                return
            wa, wb = widen(t, a, b)
            kd = kind_of(t[a:b], new, t[wa:wb], wide)
            if kd == "word" and ocr_like(*said_ops):
                kd = "ocr_like"
            cands.append(dict(t=u["t0"], sub=i, tag=tag, kind=kd, said=t[a:b], ref=new, span=[a, b], sub_text=t, fix=fix,
                              unstable=u["ocr_unstable"]))

        for tag, i1, i2, j1, j2 in ops:
            if tag == "equal":
                continue
            if tag == "insert":
                if i1 == 0 or i1 == len(S):
                    continue   # run 앞뒤 원고 넘침: 클립이 문장 일부만 씀
                u = subs[sown[i1 - 1]]
                if heard is not None and not heard_has(heard, u["t0"] - pad, u["t1"] + pad, R[j1:j2]):
                    continue   # 말에도 없으면 편집이 자른 말
                x = i1 if sown[i1] != u["i"] and spos[i1] == 0 else i1 - 1   # 다음 줄 맨 앞 자리면 그 줄에 붙인다
                t = subs[sown[x]]["text"]
                if x == i1:
                    at = 0
                else:   # 앞 글자 뒤가 어절 경계(공백·줄 끝)면 그 자리에 끼움, 어절 안이면 어절째 바꿈
                    e = spos[x] + 1
                    at = e if e == len(t) or not t[e].strip() or PUNCT.match(t[e]) else None
                add(sown[x], "missing", [x], range(j1, j2), ("", R[j1:j2]), at)
                continue
            if tag == "delete" and (i1 == 0 or i2 == len(S)):
                continue   # run 앞뒤 자막 넘침: 그 말의 원고 자막이 띠에 안 잡힘(뽑은 장 사이에 바뀜)
            lines = sorted(set(sown[i1:i2]))
            for n, i in enumerate(lines):   # 여러 줄에 걸친 차이는 줄마다; 원고 글자는 줄 글자 수 비율로 나눔
                xs = [x for x in range(i1, i2) if sown[x] == i]
                if tag == "replace":
                    k0 = j1 + (j2 - j1) * (xs[0] - i1) // (i2 - i1); k1 = j1 + (j2 - j1) * (xs[-1] + 1 - i1) // (i2 - i1)
                    js = range(k0, k1 if n < len(lines) - 1 else j2)
                else:
                    js = []
                add(i, "replace" if tag == "replace" else "extra", xs, js, (S[i1:i2], R[j1:j2]))
    order = {"num": 0, "num_fmt": 1, "latin": 2, "word": 3, "ocr_like": 4}   # screen 후보는 rank 5
    for c in cands:
        c["rank"] = order[c["kind"]]
    return cands


def consensus(per_var):
    """첫 읽기의 후보 중, 다른 모든 읽기에도 같은 자막·같은 종류(replace/extra 는 어절 범위가 겹침, missing 은 빠진 말이 비슷)의 후보가 있는 것만."""
    first, others = per_var[0], per_var[1:]
    def same(c, d):
        if c["sub"] != d["sub"] or c["tag"] != d["tag"]:
            return False
        if c["tag"] == "missing":
            return difflib.SequenceMatcher(None, norm(c["ref"])[0], norm(d["ref"])[0]).ratio() >= 0.5
        return c["span"][0] < d["span"][1] and d["span"][0] < c["span"][1]
    keep = [c for c in first if all(any(same(c, d) for d in o) for o in others)]
    return keep, len(first) - len(keep)


def sheet(cands, m, band_dir, out_dir, ocr=None, per=12, frame_dir=None):
    """후보마다 [원본 띠(그 자막 시각 중 OCR 이 고칠 문구와 가장 많이 겹치는 두 장) | 자막 -> 고칠 문구] 줄을 쌓은 확인용 JPG."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 22); small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 16)
    first = {}
    for name, i in sorted(m.items()):
        first.setdefault(i, []).append(name)
    out_dir.mkdir(parents=True, exist_ok=True); files = []
    for f in out_dir.glob("cands_*.jpg"):   # 이전 실행의 시트(후보 수가 줄면 남는다)
        f.unlink()
    cs = sorted(cands, key=lambda c: c["t"])
    for k in range(0, len(cs), per):
        chunk = cs[k:k + per]; RH = 150
        im = Image.new("RGB", (1500, RH * len(chunk)), "white"); d = ImageDraw.Draw(im)
        for r, c in enumerate(chunk):
            ns = first.get(c["sub"], [])
            if ocr:
                f = norm(c["fix"])[0]
                hit = lambda n: sum(b.size for b in difflib.SequenceMatcher(None, f, norm(ocr_text(ocr.get(n)))[0], autojunk=False).get_matching_blocks())
                ns = sorted(ns, key=lambda n: -hit(n))
            if c["tag"] == "screen":   # 화면 낱말이 나온 원본 프레임(카드에서 왔으면 빈칸)
                if c.get("frame") and frame_dir:
                    im.paste(Image.open(frame_dir / c["frame"]).convert("RGB").resize((267, 150)), (0, r * RH))
                ns = []
            for q, n in enumerate(ns[:2]):
                b = Image.open(band_dir / n).convert("RGB"); b = b.resize((750, b.height * 750 // b.width))
                im.paste(b, (0, r * RH + q * (RH // 2)))
            d.text((760, r * RH + 4), f'{fmt_t(c["t"])}  {c["kind"]} {c["tag"]}  [{c["said"] or ""}] -> [{c["ref"]}]', fill="blue", font=small)
            d.text((760, r * RH + 34), "자막: " + c["sub_text"], fill="black", font=font)
            d.text((760, r * RH + 74), ("화면 기준: " if c["tag"] == "screen" else "원고: ") + c["fix"], fill="darkred", font=font)
            d.line((0, r * RH + RH - 1, 1500, r * RH + RH - 1), fill="gray")
        f = out_dir / f"cands_{k // per:02d}.jpg"; im.save(f, quality=85); files.append(f)
    return files


# ---- 화면 글자 대조(--screen): 원고 자막이 없는 구간용. 원본 장표 글자(전체 프레임 OCR)와 편집 카드 글자를 사전으로 쓴다 ----
SCREEN_WIN = 15.0   # 자막 앞뒤 이 초 안의 장표·카드 글자만 사전으로(장표 제목·카드는 말보다 앞서거나 늦게 나온다)


def extract_frames(subs, segs, d, fps=30.0):
    """자막마다 가운데 시각의 원본 전체 프레임 PNG(있으면 건너뜀). 반환 {이름: 자막 i}."""
    d.mkdir(parents=True, exist_ok=True); m = {}
    done = d / "frames.json"
    if done.exists():
        return json.loads(done.read_text(encoding="utf-8"))
    for u in subs:
        ps = pieces(segs, u["t0"], u["t1"], fps)
        if not ps:
            continue
        path, s0, dur = max(ps, key=lambda p: p[2])
        n = f"f{u['i']:04d}.png"
        if not (d / n).exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s0 + dur / 2:.3f}", "-i", str(path), "-frames:v", "1", str(d / n)], check=True)
        if (d / n).exists():
            m[n] = u["i"]
    done.write_text(json.dumps(m), encoding="utf-8")
    return m


def load_cards(job, fps=30.0):
    """편집 카드 글자 [(완성본 초, 글)]: props events(b-roll 제외)의 text 값 전부(items·answer 안 포함)."""
    job = Path(job); off = 0; out = []
    names = [Path(l.split("'")[1]).stem for l in (job / "concat.txt").read_text(encoding="utf-8").splitlines() if "'" in l]
    def walk(o, t):
        if isinstance(o, dict):
            t = o.get("t", o.get("t0", t))
            if isinstance(o.get("text"), str):
                out.append((off / fps + t, o["text"]))
            for v in o.values():
                if isinstance(v, (dict, list)):
                    walk(v, t)
        elif isinstance(o, list):
            for v in o:
                walk(v, t)
    for nm in names:
        p = json.loads((job / "build" / nm / "props.json").read_text(encoding="utf-8"))
        walk([e for e in p["events"] if e.get("type") != "broll"], 0.0)
        off += p["durationInFrames"]
    return out


def jamo_str(w):
    return "".join("".join(jamo(c)) for c in w)


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


WORD = re.compile(r"[가-힣]{2,}|[A-Za-z][A-Za-z0-9]+")


def screen_check(subs, frame_txt, cards, win=SCREEN_WIN):
    """자막 어절 앞부분이 근처 화면 글자(장표 OCR·카드) 낱말과 자모 1~2개만 다르고, 자막 쪽 표기는 화면 어디에도 없으면 후보.
    frame_txt: [(초, 글, 출처)] 원본 장표 OCR 줄, cards: [(초, 글)]. 조사는 자막 어절 끝에 붙어 있으므로 화면 낱말 길이만큼 앞부분을 비교한다.
    마지막 음절만 다른 것(돈이/돈의, 건수가/건수로: 조사·어미)은 뺀다."""
    cands = []
    items = [tuple(f) + (None,) * (4 - len(f)) for f in frame_txt] + [(x, t, "card", None) for x, t in cards]
    every = {w for _, t, _, _ in items for w in WORD.findall(t)}   # 영상 전체 화면 낱말: 자막 표기가 화면 어딘가에 있으면 실제 낱말로 본다
    for u in subs:
        tm = (u["t0"] + u["t1"]) / 2
        src, where = {}, {}
        for x, t, k, nm in items:
            if abs(x - tm) <= win:
                for w in WORD.findall(t):
                    src.setdefault(w, set()).add(k)
                    if nm:
                        where.setdefault(w, []).append(nm)
        vocab = set(src)
        if not vocab:
            continue
        for mt in WORD.finditer(u["text"]):
            w = mt.group()
            if any(v.startswith(w) or w.startswith(v) for v in vocab):
                continue   # 화면에 같은 표기가 있음
            best = None
            for v in vocab:
                # 사전 낱말은 두 번 이상 본 것만: 장표 OCR 두 장 이상(한 장 오독 거름) 또는 카드+장표. 카드 하나만이면 다른 낱말일 때가 많았다(12-26·27)
                if len(set(where.get(v, []))) < 2 and not ("card" in src[v] and where.get(v)):
                    continue
                if len(v) > len(w) or bool(re.match(r"[가-힣]", v)) != bool(re.match(r"[가-힣]", w)):
                    continue
                if w[:len(v) - 1] == v[:-1]:
                    continue   # 마지막 음절만 다름: 조사·어미 차이
                if any(e.startswith(w[:len(v)]) for e in every):
                    continue   # 자막 쪽 표기(같은 길이 앞부분)도 영상 어딘가 화면에 있음: 다른 낱말(계정/고정, 자주/제주)
                dj = lev(jamo_str(w[:len(v)]), jamo_str(v))
                if 0 < dj <= (1 if len(v) == 2 else 2) and (best is None or dj < best[0]):
                    best = (dj, v)
            if best:
                v = best[1]; a, b = mt.span()
                new = v + w[len(v):]
                cands.append(dict(t=u["t0"], sub=u["i"], tag="screen", kind=kind_of(w, new), said=w, ref=new, span=[a, b], sub_text=u["text"],
                                  fix=u["text"][:a] + new + u["text"][b:], unstable=False, rank=5, dist=best[0], src=sorted(map(str, src[v])), frame=where.get(v, [None])[0]))
    return cands


def fmt_t(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("job"); ap.add_argument("--work", required=True); ap.add_argument("--band-y", type=int, default=BAND_Y)
    ap.add_argument("--src-root"); ap.add_argument("--json")
    ap.add_argument("--sheet", action="store_true", help="후보 확인 시트 <work>/sheet/cands_NN.jpg")
    ap.add_argument("--screen", action="store_true", help="원고 자막이 없는 줄을 근처 장표(원본 전체 프레임 OCR)·편집 카드 글자와도 대조")
    a = ap.parse_args()
    job = Path(a.job); work = Path(a.work); work.mkdir(parents=True, exist_ok=True)
    subs = load_subs(job)
    segs, _, _ = load_job(job, src_root=a.src_root)
    m = extract_bands(subs, segs, work / "band", a.band_y)
    hp = job / "heard.json"
    heard = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else None
    per, refs = [], None
    dirs = make_variants(work / "band", list(m)) if m else {}
    for v in VARIANTS:
        ocr = run_ocr(dirs[v]) if m else {}
        r = build_refs(subs, m, ocr, 1 if v == "raw" else 2)   # subs 의 cover·ocr 표시는 마지막(raw) 읽기 기준
        per.append(compare(subs, r, heard)); refs = refs or r
    cands, n_drop = consensus(per)
    cov = sum(1 for u in subs if u.get("cover"))
    out = Path(a.json) if a.json else work / "subqc.json"
    out.write_text(json.dumps(dict(job=str(job), n_subs=len(subs), covered=cov, refs=[dict(r, subs=sorted(r["subs"])) for r in refs],
                                   cands=cands, ocr_dropped=n_drop, per_variant=[len(x) for x in per]), ensure_ascii=False, indent=1), encoding="utf-8")
    if a.screen:   # 원고 자막이 안 보인 자막 줄만
        fm = extract_frames(subs, segs, work / "frame")
        focr = run_ocr(work / "frame") if fm else {}
        ft = []
        for n, i in fm.items():   # 장표 OCR 줄마다 (초, 글, 'h<글자 높이>')
            ls = (focr.get(n) or {}).get("lines") or []
            for l in ([ls] if isinstance(ls, dict) else ls):
                if l["y1"] - l["y0"] >= 20:   # 시연 화면의 작은 UI 글자(높이 10px 안팎)는 OCR 오독이 많아 뺀다
                    ft.append(((subs[i]["t0"] + subs[i]["t1"]) / 2, l["text"], f'h{l["y1"] - l["y0"]}', n))
        sc = screen_check([u for u in subs if not u.get("cover")], ft, load_cards(job))
        cands += sc
    if a.sheet and cands:
        sheet(cands, m, work / "band", work / "sheet", run_ocr(work / "band") if m else None, frame_dir=work / "frame")
    for c in sorted(cands, key=lambda c: (c["rank"], c["t"])):
        print(f'{fmt_t(c["t"])} {c["kind"]:7s} {c["tag"]:7s} [{c["said"] or ""}] -> [{c["ref"]}]{" (OCR불안정)" if c["unstable"] else ""}'
              f'{" src=" + ",".join(c["src"]) if c.get("src") else ""}'
              f' | {c["sub_text"]} => {c["fix"]}')
    print(f"subs {len(subs)}, 원본 자막 대조 {cov} ({cov / max(len(subs), 1):.0%}), 읽기별 후보 {[len(x) for x in per]},"
          f" 세 읽기 모두 다른 후보 {len(cands)} (OCR 오독으로 거른 {n_drop}) -> {out}")


if __name__ == "__main__":
    main()
