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
  원고 없는 대조(늘 돈다, 2차 2026-12-29): lex = 브랜드·외래어 표기 사전(LEX)과 자모 1~2개 다르거나 띄어쓰기만 다름,
     rule = '-엇-' 오기·줄 첫머리 조각('.com', '원이 2만'), drop = 클립 시작에 걸친 원본 stt 단어가 자막에서 빠짐(렌더 전, 받아쓰기 없이).
  --asr: 위에 더해 CPU faster-whisper small 로 job 클립 소리를 받아쓰고(편당 약 5분), heard.json(렌더 후)이 있으면 둘이 같게(또는 둘 다
     자모 2개 안에서 다르게) 들은 자막 차이(asr·asr_missing·asr_extra)와 카드 낱말+받아쓰기(card)를 낸다. ㅔ/ㅐ·예요/에요·ㅎ 약화·영문/한글·
     같은 수 표기처럼 귀로 못 가르는 차이는 버린다(by_ear). 원고 띠 후보와 같은 자리면 띠 후보만 남긴다.
출력: <work>/subqc.json {cands[], refs, covered, hearers} + 화면 표. --sheet 면 <work>/sheet/cands_NN.jpg(원본 띠 | 자막 | 원고). 캐시: <work>/band/, frame/.
사용: python analyze/subqc.py JOB --work DIR [--sheet] [--screen] [--asr [small]]
      JOB 예: D:/AI윙스랩_새소스/시스템/jobs/<날짜> (원본 폴더는 transqc 와 같음: 기본 <시스템>/../원본, TRANSQC_SRC_ROOT)
성능(2026-12-29, research/findings/2026-12-29_subqc.md): 원고 자막이 박힌 편에서 검수 직원이 찾은 자막 오기 14 중 12(대소문자 2 는
      일부러 안 봄), 후보 30 중 틀린 후보 8(7 은 ocr_like 로 맨 뒤). 원고 자막이 없는 원본에서는 대조 0~1%.
      원고 없는 대조(여행 5편, 2차): 검수 문서 12-28 자막 낱말·브랜드 오기·누락 9곳 중 9(--asr + heard), small 만 6, 받아쓰기 없이 5.
      후보 146 중 틀림 5·판단 불가 6. 대부분은 drop(빠진 첫 낱말, 받아쓰기로 확인 100/104)과 유령 단어(ghostqc 와 겹침).
      비여행(농수산·토스 강의, 3차 subqc3): 띠 대조는 원고 자막이 없어 장표·시연 글자를 읽은 후보뿐(12-24 15·12-26 16 모두 틀림) -> 대조 10% 미만 편은 버림.
      숨은 자막(shout·punch·qcard 아래, hid)의 drop 은 내지 않고 다른 후보는 hidden 표시. 규칙 '에요->예요'·'5 -6억' 과 사전 5개를 더함.
      --asr 는 군말·소리 같은 표기(연음·유음화·비음화)·끝 어미만 다름·입말/글말 차이를 버림. 강의에서 asr 정밀도는 여전히 낮다(findings 3차).
한계: 원본에 박힌 원고 자막이 없는 구간(장표만, 서론·결론 카메라)은 띠 대조를 못 한다(covered 비율 출력). 원고 없는 대조는 받아쓰기 둘이
      같이 틀린 말(묻고/묶고 -> 묵고)·사전에 없는 고유명사를 못 잡는다. 후보이며 사람이 시트로 확정.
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


HID_MIN = 0.9   # 자막 시간의 이 비율 넘게 숨으면 '숨은 자막'(사람 검수 12-25 '거의 숨음' vis 0.07 = hid 0.93)
HIDERS = ("shout", "punch", "qcard")   # 편집기 Wings.tsx 가 이 이벤트가 떠 있는 동안 일반 자막을 그리지 않는다(3차: 농수산 drop 후보 2개가 화면에 없던 자막)


def load_subs(job, fps=30.0):
    """완성본 시각의 자막 [{i, t0, t1, text, sec, hid, hid0}] (구간 오프셋 = 앞 구간 durationInFrames 합).
    hid = 자막 시간 중 shout·punch·qcard 가 떠서 자막이 안 보이는 비율, hid0 = 자막 시작 때 숨어 있음."""
    job = Path(job); off = 0; subs = []
    names = [Path(l.split("'")[1]).stem for l in (job / "concat.txt").read_text(encoding="utf-8").splitlines() if "'" in l]
    for nm in names:
        p = json.loads((job / "build" / nm / "props.json").read_text(encoding="utf-8"))
        hide = [(e["t0"], e["t1"]) for e in p.get("events", []) if e.get("type") in HIDERS and "t0" in e and "t1" in e]
        for u in p["subs"]:
            d = max(u["t1"] - u["t0"], 1e-6)
            hid = min(1.0, sum(max(0.0, min(b, u["t1"]) - max(a, u["t0"])) for a, b in hide) / d)
            subs.append(dict(i=len(subs), t0=round(off / fps + u["t0"], 3), t1=round(off / fps + u["t1"], 3), text=u["text"], sec=nm,
                             hid=round(hid, 2), hid0=any(a <= u["t0"] + 0.05 < b for a, b in hide)))
        off += p["durationInFrames"]
    return subs


BAND_MIN_COVER = 0.10   # 띠 대조 자막이 이 비율 미만이면 띠 후보를 버린다(맞은 편 12-29-19 85%, 틀린 편 12-24 4%·12-26-19·12-27-19 1%)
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
            d.text((760, r * RH + 74), ("화면 기준: " if c["tag"] == "screen" else "원고: " if c["tag"] in ("replace", "missing", "extra") else "받아쓰기·사전: ") + c["fix"], fill="darkred", font=font)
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


def screen_check(subs, frame_txt, cards, win=SCREEN_WIN, need2=True):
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
                if need2 and len(set(where.get(v, []))) < 2 and not ("card" in src[v] and where.get(v)):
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


# ---- 원고 자막이 없을 때(--asr): 다른 받아쓰기 두 개와 대조 + 표기 사전·규칙 ----
def hear_diff(subs, words, maxlen=8):
    """자막 전체 글자열과 받아쓰기 words [{w,s,e}] 글자열을 글자 단위로 정렬해 다른 곳 [(자막 i, a, b, 자막 어절, 받아쓰기 말, 받아쓰기 다른 글자)].
    a==b 면 자막 a 자리에 받아쓰기 말이 빠짐. maxlen 글자 넘는 차이(편집 자름·환각·정렬 어긋남)는 버린다."""
    S, spos, sown = "", [], []
    for u in subs:
        n, p = norm(u["text"]); S += n; spos += p; sown += [u["i"]] * len(n)
    H, hw = "", []
    for k, w in enumerate(words):
        n = norm(w["w"])[0]; H += n; hw += [k] * len(n)
    ops = merge_ops(difflib.SequenceMatcher(None, S, H, autojunk=False).get_opcodes(), sown)
    s2h = {i1 + d: j1 + d for t, i1, i2, j1, j2 in ops if t == "equal" for d in range(i2 - i1)}
    said = lambda js: " ".join(words[k]["w"].strip() for k in sorted({hw[j] for j in js}))
    out = []
    for t, i1, i2, j1, j2 in ops:
        if t == "equal" or max(i2 - i1, j2 - j1) > maxlen or not S:
            continue
        if t == "insert":   # 자막에 없는 말: 앞 글자 뒤가 어절 끝이면 그 자리, 아니면 앞 어절째 바꿈
            x = max(i1 - 1, 0); i = sown[x]; s = subs[i]["text"]; e = spos[x] + 1 if i1 else 0
            if i1 < len(S) and sown[i1] != i and spos[i1] == 0 and i1:   # 다음 줄 맨 앞
                i, s, e = sown[i1], subs[sown[i1]]["text"], 0
            if e == 0 or e == len(s) or not s[e].strip() or PUNCT.match(s[e]):
                out.append((i, e, e, "", said(range(j1, j2)), H[j1:j2])); continue
            spans = [(i, s, *words_span(s, e - 1, e))]
        else:   # 여러 줄에 걸치면 줄마다(받아쓰기 글자는 첫 줄에)
            spans = []
            for i in sorted(set(sown[i1:i2])):
                xs = [x for x in range(i1, i2) if sown[x] == i]; s = subs[i]["text"]
                spans.append((i, s, *words_span(s, spos[xs[0]], spos[xs[-1]] + 1)))
        for k, (i, s, a, b) in enumerate(spans):
            inw = [x for x in range(len(S)) if sown[x] == i and a <= spos[x] < b]
            js = sorted((set(range(j1, j2)) if k == 0 else set()) | {s2h[x] for x in inw if x in s2h})
            out.append((i, a, b, s[a:b], said(js) if js else "", H[j1:j2] if k == 0 else ""))
    return out


NASAL = {"ㄱ": "ㅇ", "ㄲ": "ㅇ", "ㅋ": "ㅇ", "ㄷ": "ㄴ", "ㅅ": "ㄴ", "ㅆ": "ㄴ", "ㅈ": "ㄴ", "ㅊ": "ㄴ", "ㅌ": "ㄴ", "ㅂ": "ㅁ", "ㅍ": "ㅁ"}
ENDINGS = set("면는지기고게서요다도만진은을를이가")
FILLERS = {"자", "네", "음", "어", "아", "그", "뭐", "좀", "이제", "막", "예"}
EAR_SAME = {ord(a): b for a, b in zip("ㅐㅒㅙㅚ", "ㅔㅖㅞㅞ")}   # 소리로 못 가르는 모음(지금 한국어 발음에서 같음)


COLLOQ = [("요거", "이거"), ("것", "거"), ("지는", "진")]   # 입말/글말 같은 뜻(이것/이거, 요거/이거, 높지는/높진): 자막이 다듬은 것이지 오기가 아님(3차 8개)


def colloq(w):
    for a, b in COLLOQ:
        w = w.replace(a, b)
    return w


def sound(w):
    """정규화한 글자열 -> 음절별 (초성, 중성, 종성) 소리값: 연음(받침 + ㅇ 초성: 물을->무를, ㅎ 받침은 사라짐), 유음화(ㄴㄹ·ㄹㄴ->ㄹㄹ), 비음화만."""
    js = [list(jamo(c)) for c in w]
    for a, b in zip(js, js[1:]):
        if not b[1]:
            continue   # 한글 아님
        if a[2] and len(a[2]) == 1 and b[0] == "ㅇ" and a[2] != "ㅇ":
            b[0] = "" if a[2] == "ㅎ" else a[2]; a[2] = ""
        elif (a[2], b[0]) in (("ㄴ", "ㄹ"), ("ㄹ", "ㄴ")):
            a[2] = b[0] = "ㄹ"
        elif b[0] in ("ㄴ", "ㅁ") and a[2] in NASAL:
            a[2] = NASAL[a[2]]   # 비음화(작목반/장목반, 입니다/임니다)
    return [tuple(j) for j in js]


def by_ear(s, h, line):
    """자막 어절 s 와 받아쓰기 h 의 차이가 귀로 가릴 수 있는 것인가. 아니면(맞춤법·표기만 다름) False:
    ㅔ/ㅐ 류 모음·예요/에요·돼/되, 한 글자 끼움('떨어진다고'/'떨어진다라고'), 영문/한글 표기(Lite/라이트), 같은 수의 다른 표기(다섯/5),
    자막이 사전 표기인데 받아쓰기가 아닌 것(숏폼/쇼폼)."""
    if not s:   # 빠진 말은 귀로 가린다. 다만 그 수가 이미 줄에 있으면 표기 차이('9:16' 줄에 받아쓰기 '9대')
        return not (num_values(h) and set(num_values(h)) <= set(num_values(line)))
    if not h:
        return True
    sp = lambda x: "".join(("ㅇ" if k and j[0] == "ㅎ" else j[0]) + (j[1] + j[2]).translate(EAR_SAME)   # 낱말 안 ㅎ 은 약하게 나서(제휴/제유) ㅇ 으로
                           for k, j in enumerate(sound(colloq(re.sub("예요", "에요", re.sub("돼", "되", norm(x)[0]))))))
    if sp(s) == sp(h) or (len(norm(h)[0]) > len(norm(s)[0]) and sp(h) in sp(line)):
        return False   # 소리가 같음(연음 무를/물을·대과는/대관은, 유음화 한라봉/할라봉), 받아쓰기 어절이 앞뒤 자막 어절까지 품은 것(판 분은/판부는)
    a, b = norm(s)[0], norm(h)[0]
    ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
    if len(ops) == 1 and ops[0][0] in ("insert", "delete") and max(ops[0][2] - ops[0][1], ops[0][4] - ops[0][3]) == 1:
        return False
    if re.search(r"[A-Za-z]", s + h):
        return False
    if len(a) == len(b) > 1 and a[:-1] == b[:-1] and {a[-1], b[-1]} <= ENDINGS:
        return False   # 끝 음절 어미만 다름(끝내면/끝내는, 상하기/상하지): 3차 농수산 2편 5개 모두 받아쓰기 쪽이 틀림
    h = re.sub(r"(?<=\d)\s*([,.])\s*(?=\d)", r"\1", h)   # 받아쓰기 '55 ,000원'·'10 .6' 은 한 수
    if num_values(h) and set(num_values(h)) <= set(num_values(line)):
        return False
    if any(L in re.sub(r"\s", "", s) and L not in re.sub(r"\s", "", h) for L in (re.sub(r"\s", "", x) for x in LEX)):
        return False
    return True


def heard_diffs(subs, hearers):
    """받아쓰기마다 귀로 가릴 수 있는 차이만 [[(i, a, b, 자막 어절, 받아쓰기 말, 받아쓰기 글자)], ...]."""
    return [[d for d in hear_diff(subs, w) if by_ear(d[3], d[4], subs[d[0]]["text"])] for w in hearers]


def asr_vote(subs, hearers):
    """받아쓰기 둘 이상이 같은 자막 자리에서 자막과 다르고 서로는 같게(정규화 80%) 들었으면 후보. hearers: [words, ...]."""
    diffs = heard_diffs(subs, hearers)
    cands, seen = [], set()
    for i, a, b, s, h, hc in diffs[0]:
        if not norm(h)[0] and not norm(s)[0]:
            continue
        jd = lambda x, y: lev(jamo_str(norm(x)[0]), jamo_str(norm(y)[0]))
        # 같게 들었거나, 둘 다 자모 2개 안에서 자막과 다르게 들었으면(노울 -> 노올/노을: 받아쓰기끼리도 다르지만 자막 표기를 아무도 안 들음)
        same = lambda d: d[0] == i and (d[1] < b and a < d[2] if b > a else abs(d[1] - a) <= 1) and \
            (difflib.SequenceMatcher(None, hc, d[5]).ratio() >= 0.8 or (s and h and d[3] and d[4] and jd(s, h) <= 2 and jd(s, d[4]) <= 2))
        if all(any(same(d) for d in o) for o in diffs[1:]) and (i, a) not in seen:
            if not (s and h) and norm(s or h)[0] in FILLERS:
                continue   # 군말('자', '네'): 강의 자막은 일부러 빼고, Whisper 는 군말을 자주 안 적는다(3차: 비여행 3편 asr_missing 16·asr_extra 10 모두 군말, 판단 불가 포함)
            seen.add((i, a)); u = subs[i]; t = u["text"]
            fix = re.sub(r"\s+", " ", t[:a] + (" " if a == b else "") + h + (" " if a == b else "") + t[b:]).strip()
            if norm(fix)[0] == norm(t)[0]:
                continue
            kd = kind_of(s, h) if s and h else ("num" if num_values(h) or num_values(s) else "word")
            cands.append(dict(t=u["t0"], sub=i, tag="asr" if s and h else "asr_missing" if h else "asr_extra", kind=kd, said=s, ref=h, span=[a, b],
                              sub_text=t, fix=fix, unstable=False))
    return cands


def num_heard(subs, hearers):
    """받아쓰기 하나라도 자막 수와 다른 값을 들은 곳(asr_num). 수는 받아쓰기끼리 갈려도 낸다: 3차 12-23 '만 7백 원'(heard)/'17,000원'(small, 자막과 같음)
    — 자막 17,000 은 계산상 틀린 값(사람 검수 high). 띄어 쓴 수('6천 2백원', '55 ,000')는 공백을 지우고 값을 비교한다."""
    nv = lambda x: set(num_values(re.sub(r"\s+", "", x)))
    cands, seen = [], set()
    for k, ds in enumerate(heard_diffs(subs, hearers)):
        for i, a, b, s, h, hc in ds:
            hv = nv(h)
            if s and hv and nv(s) and not hv <= nv(subs[i]["text"]) and (i, a) not in seen:
                seen.add((i, a)); t = subs[i]["text"]
                cands.append(dict(t=subs[i]["t0"], sub=i, tag="asr_num", kind="num", said=s, ref=h, span=[a, b], sub_text=t,
                                  fix=re.sub(r"\s+", " ", t[:a] + h + t[b:]).strip(), unstable=False, hearer=k))
    return cands


def card_check(subs, cards, hearers):
    """편집 카드 낱말(±15초)과 자모 1~2개 다른 자막 어절 중, 받아쓰기 하나라도 그 자리를 자막과 다르게 들은 것(카드만으로는 다른 낱말일 때가 많다)."""
    diffs = [d for x in heard_diffs(subs, hearers) for d in x]
    return [dict(c, tag="card") for c in screen_check(subs, [], cards, need2=False)
            if any(d[0] == c["sub"] and d[1] < c["span"][1] and c["span"][0] < max(d[2], d[1] + 1) for d in diffs)]


# 브랜드·서비스·외래어 표기 사전(lab 문서·검수 문서·AI윙스랩 장표에서 확인한 표기). shortcut: 손으로 모은 목록, 새 편에 새 이름이 나오면 더한다
LEX = ["앰배서더", "여기어때", "트립닷컴", "마이리얼트립", "아고다", "에어비앤비", "스마트스토어", "인스타그램", "제미나이", "쇼핑숏폼", "쿠팡 파트너스",
       "인포크링크", "샤오홍슈", "유튜브 쇼츠", "캡컷", "스레드", "틱톡", "숏폼",
       "홈택스", "로켓프레시", "로켓그로스", "로켓배송", "윙스팜"]   # 3차(농수산 강의): 22편에서 홈택스 1·로켓프레시 3·로켓배송 띄움 1 걸림. '상세페이지'는 띄어 써도 맞아 뺌(46곳)   # 2음절은 lex_check 가 안 보고 asr 보호에만


def lex_check(subs, lex=LEX, card_words=()):
    """자막 어절(이웃 어절과 붙여 본 것 포함)이 사전 표기와 자모 1~2개(3음절 이하 1개) 다르거나 띄어쓰기만 다르면 후보.
    card_words: 편집 카드 글자 낱말(3음절 이상) — 같은 영상 안 표기라 사전에 더한다."""
    terms = {re.sub(r"\s", "", x): x for x in list(lex) + list(card_words)}
    cands = []
    for u in subs:
        t = u["text"]; toks = list(re.finditer(r"[가-힣A-Za-z]+", t))
        for k in range(len(toks)):
            for n in (1, 2, 3):
                if k + n > len(toks):
                    break
                a, b = toks[k].start(), toks[k + n - 1].end()
                if n > 1 and not re.fullmatch(r"[가-힣A-Za-z ]+", t[a:b]):
                    break
                w = re.sub(r"\s", "", t[a:b])
                for L, show in terms.items():
                    if len(L) < 3 or len(w) < len(L) or (n > 1 and len(re.sub(r"\s", "", t[a:toks[k + n - 2].end()])) >= len(L)):
                        continue   # 앞 n-1 어절만으로 이미 사전 길이를 채우면 n 어절째는 안 봄
                    p = w[:len(L)]
                    if p == L:
                        e = a + [k2 for k2, ch in enumerate(t[a:b]) if not ch.isspace()][len(L) - 1] + 1   # 사전 길이만큼 덮는 원문 끝
                        if " " not in show and " " in t[a:e]:   # 사전은 붙여 쓰는데 자막은 띄움
                            new = L + w[len(L):]
                            cands.append(dict(t=u["t0"], sub=u["i"], tag="lex_space", kind="word", said=t[a:b], ref=new, span=[a, b], sub_text=t,
                                              fix=t[:a] + new + t[b:], unstable=False))
                        continue
                    d = lev(jamo_str(p), jamo_str(L))
                    if 0 < d <= (1 if len(L) <= 3 else 2) and jamo(p[0])[0] == jamo(L[0])[0]:   # 첫 초성은 같아야(엠/앰은 됨)
                        new = show + w[len(L):]
                        cands.append(dict(t=u["t0"], sub=u["i"], tag="lex", kind="word", said=t[a:b], ref=new, span=[a, b], sub_text=t,
                                          fix=t[:a] + new + t[b:], unstable=False, dist=d, n=n))
    out, seen = [], set()
    for c in sorted(cands, key=lambda c: (c["sub"], c["span"][0], c.get("dist", 0))):   # 같은 자리는 하나만
        if (c["sub"], c["span"][0]) not in seen:
            seen.add((c["sub"], c["span"][0])); out.append(c)   # 같은 시작에서 1어절·2어절 둘 다 걸리면 짧은 쪽(먼저 나온 것)
    return out


# 맞춤법·끊김 규칙(지어낸 예: '먹엇다' -> 먹었다, 줄이 '원이'·'.com' 으로 시작 -> 앞 줄 끝 숫자·낱말이 떨어짐)
RULES = [(re.compile(r"(?<=[가-힣])(?<!무)엇(?=[다대던고어는지요])"), "었", "-엇- (었/어)"),
         (re.compile(r"^(?:[.%]|원[이은을]? )"), None, "줄 첫머리 조각(앞 숫자·낱말 빠짐)"),
         # 받침 없는 말 + '에요' -> '예요'(가지에요·찾기에요·순서에요). '아니에요'·'-이에요'는 맞는 표기. 3차: 비여행 22편 14곳 중 14곳 오기
         (re.compile(r"(?<=[라다시])구요"), "고요", "'-구요' (고요)"),   # 3차: 22편 4곳(들더라구요·켜 두시구요) 모두 비표준
         (re.compile(r"(?<=\d)\s*-\s*(?=\d)"), "~", "수 범위 하이픈·공백 (5 -6억 -> 5~6억)"),   # 3차: 22편 3곳 모두 오기
         (re.compile(r"(?<=[가-힣])(?<![이니])에요"), "예요", "받침 없는 말 뒤 '에요' (예요)", lambda t, m: jamo(t[m.start() - 1])[2] == "")]


def split_check(subs, lex=LEX, gap=0.3):
    """이어진 두 자막 줄(틈 gap 초 이하)에 한 낱말·수가 쪼개진 곳(split): 줄 끝 어절 + 다음 줄 첫 어절을 붙이면 띄어쓰기 없는 사전 낱말이 되거나
    ('쇼핑' / '숏폼까지'), 줄 끝이 수·'N월' 이고 다음 줄이 숫자로 시작('5만 2천' / '9백원에', '2월' / '4일부터'). 3차: 22편 8곳 모두 쪼개짐."""
    terms = [x for x in lex if " " not in x and len(x) >= 3]
    out = []
    for u, v in zip(subs, subs[1:]):
        a, b = u["text"].strip(), v["text"].strip()
        if not a or not b or v["t0"] - u["t1"] > gap:
            continue
        ta, tb = a.split()[-1], b.split()[0]
        j = re.sub(r"[^가-힣A-Za-z0-9]", "", ta + tb)
        if any(x in j and x not in ta and x not in tb for x in terms) or \
                (re.search(r"\d[천백만억]?$|\d+월$", ta) and re.match(r"[0-9]", tb)):
            out.append(dict(t=v["t0"], sub=v["i"], tag="split", kind="word", said=ta + " / " + tb, ref=ta + tb, span=[0, len(tb)], sub_text=b,
                            fix=f"앞 줄 끝 '{ta}' → 이 줄 앞으로 옮김", unstable=False))
    return out


def rule_check(subs):
    cands = []
    for u in subs:
        t = u["text"]
        for rx, rep, why, *ok in RULES:
            for m in rx.finditer(t):
                if ok and not ok[0](t, m):
                    continue
                a, b = words_span(t, m.start(), max(m.end(), m.start() + 1))
                new = t[a:b].replace(m.group(), rep, 1) if rep else "?"
                cands.append(dict(t=u["t0"], sub=u["i"], tag="rule", kind="word", said=t[a:b], ref=new, span=[a, b], sub_text=t,
                                  fix=t[:a] + new + t[b:] if rep else why, unstable=False, why=why))
    return cands


def hear_job(job, cache, model="small"):
    """job 클립 원본 소리를 완성본 시각에 놓고 CPU faster-whisper 로 받아쓴 words [{w,s,e,p}] (cache 있으면 읽음). 배경음악·효과음은 없다."""
    if Path(cache).exists():
        return json.loads(Path(cache).read_text(encoding="utf-8"))
    import numpy as np
    from cutaudit import from_jobs, SR
    from faster_whisper import WhisperModel
    clips = from_jobs(job)
    au = np.zeros(int(max(c["T"] + c["b"] - c["a"] for c in clips) * SR) + SR, np.float32)
    for c in clips:
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{c['a']:.3f}", "-t", f"{c['b'] - c['a']:.3f}", "-i", c["src"], "-vn", "-ac", "1", "-ar", str(SR),
                                          "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
        i = int(round(c["T"] * SR)); au[i:i + len(x)] = x[:len(au) - i]
    m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=4)
    ws = [dict(w=w.word, s=round(w.start, 3), e=round(w.end, 3), p=round(w.probability, 3))
          for s in m.transcribe(au, language="ko", word_timestamps=True, vad_filter=True, beam_size=5, condition_on_previous_text=False)[0] for w in s.words]
    Path(cache).write_text(json.dumps(ws, ensure_ascii=False), encoding="utf-8")
    return ws


def drop_check(subs, clips, words_of, into=0.1):
    """렌더 전, 받아쓰기 없이: 클립 시작(원본 a)에 걸친 원본 stt 단어(s < a < e - into)가 그 클립 첫 자막 줄 맨 앞에도, 앞 줄 끝에도 없으면 '빠진 첫 낱말'.
    원본 stt 단어 시각이 실제 소리보다 0.3~0.6초 일러서(검수 문서) 자막 만들기가 클립 시작에 걸친 단어를 버린다.
    clips: cutaudit.from_jobs 출력, words_of(clip) -> 원본 stt 단어 [{w,s,e}]."""
    cands = []
    for k, c in enumerate(clips):
        if k and clips[k - 1]["src"] == c["src"] and abs(clips[k - 1]["b"] - c["a"]) < 0.05:
            continue   # 원본이 이어지는 자리
        w = next((w for w in words_of(c) if w["s"] < c["a"] < w["e"] - into), None)
        u = min(subs, key=lambda u: abs(u["t0"] - c["T"]), default=None)
        if not w or u is None or abs(u["t0"] - c["T"]) > 1.0 or u.get("hid0"):
            continue   # hid0: 자막 시작 때 shout·punch·qcard 가 떠 자막이 안 그려진다(빠진 낱말이 화면에 안 나옴)
        n = norm(w["w"])[0]; prev = subs[u["i"] - 1]["text"] if u["i"] else ""
        x = 3 if len(n) > 1 or n.isdigit() else 0   # 한 글자 낱말('내', '그')은 맨 앞·맨 끝만(숫자는 '5%를' 처럼 뒤에 붙음)
        head = norm(u["text"])[0][:len(n)]; tail = norm(prev)[0][-len(n):] if n else ""
        if not n or n in norm(u["text"])[0][:len(n) + x] or n in norm(prev)[0][-len(n) - x - 1:] or \
                (len(n) > 1 and min(lev(jamo_str(n), jamo_str(head)), lev(jamo_str(n), jamo_str(tail))) <= 1):   # 자막이 고친 표기(쿠킹->후킹), 앞 줄 끝에서 고친 표기(산림->살림)
            continue
        cands.append(dict(t=u["t0"], sub=u["i"], tag="drop", kind="num" if num_values(w["w"]) else "word", said="", ref=w["w"], span=[0, 0],
                          sub_text=u["text"], fix=w["w"] + " " + u["text"], unstable=False))
    return cands


def noref_check(subs, hearers, cards=(), drops=()):
    """원고 자막 없이: 표기 사전(lex) + 규칙(rule) + 빠진 첫 낱말(drops = drop_check 결과) + 받아쓰기 투표(asr) + 카드 낱말(card). 같은 자막·같은 어절 자리는 하나만(앞 순서가 이김).
    hearers: 자막과 따로 만든 받아쓰기 [words, ...] (완성본 heard.json, CPU small). 사전 근사가 여러 어절에 걸치면('여기 어디예요'~여기어때)
    받아쓰기 하나라도 그 자리를 다르게 들었을 때만 낸다."""
    diffs = [d for x in heard_diffs(subs, hearers) for d in x]
    heard_term = lambda c: any(d[0] == c["sub"] and d[1] < c["span"][1] and c["span"][0] < max(d[2], d[1] + 1) and
                               norm(c["ref"])[0][:len(norm(c["ref"])[0]) - 1] in norm(d[4])[0] for d in diffs)
    lex = [c for c in lex_check(subs) if c["tag"] == "lex_space" or c["n"] == 1 or heard_term(c)]   # 여러 어절 근사는 받아쓰기가 사전 표기로 들었을 때만   # 카드 낱말을 사전에 넣으면 조사만 다른 것이 쏟아짐(12-28: 20개)
    out, seen = [], []
    vote = asr_vote(subs, hearers) if len(hearers) >= 2 else []
    for c in lex + rule_check(subs) + split_check(subs) + [c for c in vote if c["tag"] == "asr"] + (num_heard(subs, hearers) if hearers else []) + list(drops) + [c for c in vote if c["tag"] != "asr"] + \
            (card_check(subs, cards, hearers) if hearers else []):   # 고칠 문구가 나은 쪽이 먼저(받아쓰기 바꿈이 빠진 첫 낱말보다)
        if any(c["sub"] == x["sub"] and c["span"][0] <= x["span"][1] and x["span"][0] <= c["span"][1] for x in seen):
            continue
        seen.append(c); out.append(dict(c, rank={"lex": 0, "rule": 0, "split": 1, "drop": 1, "asr_num": 1, "asr": 2, "asr_missing": 2, "card": 3}.get(c["tag"], 4)))
    return out


def fmt_t(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("job"); ap.add_argument("--work", required=True); ap.add_argument("--band-y", type=int, default=BAND_Y)
    ap.add_argument("--src-root"); ap.add_argument("--json")
    ap.add_argument("--sheet", action="store_true", help="후보 확인 시트 <work>/sheet/cands_NN.jpg")
    ap.add_argument("--screen", action="store_true", help="원고 자막이 없는 줄을 근처 장표(원본 전체 프레임 OCR)·편집 카드 글자와도 대조")
    ap.add_argument("--asr", nargs="?", const="small", help="원고 자막 없이 받아쓰기 대조(CPU faster-whisper, 기본 small, 편당 약 5분). heard.json 이 있으면(렌더 후) 둘이 같게 들은 차이만")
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
    n_lowcov = 0
    if cov < BAND_MIN_COVER * len(subs):   # 원고 자막이 박힌 원본이 아님: 띠에 걸린 장표·시연 글자를 원고로 읽은 후보뿐(3차: 12-24 15개 모두 틀림)
        n_lowcov, cands = len(cands), []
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
    n_band = len(cands); hearers = []
    if a.asr:   # 원고 자막 없이: 완성본 받아쓰기(heard.json, 렌더 후에만 있음) + CPU 받아쓰기 둘이 같게 들은 차이
        hearers = ([heard] if heard else []) + [hear_job(job, work / f"asr_{a.asr}.json", a.asr)]
    from cutaudit import from_jobs, load_words
    wcache = {}
    drops = drop_check(subs, from_jobs(job), lambda c: wcache.setdefault(c["stt"], load_words(c["stt"])))
    nr = noref_check(subs, hearers, load_cards(job), drops)
    cands += [c for c in nr if not any(c["sub"] == x["sub"] and c["span"][0] <= x["span"][1] and x["span"][0] <= c["span"][1] for x in cands)]
    for c in cands:   # 자막이 통째로 shout·punch·qcard 아래 숨은 줄: 화면에 안 나오므로 맨 뒤로(qcall 은 low 로)
        if subs[c["sub"]].get("hid", 0) >= HID_MIN:
            c["hidden"] = True; c["rank"] = c.get("rank", 0) + 10
    out = Path(a.json) if a.json else work / "subqc.json"
    out.write_text(json.dumps(dict(job=str(job), n_subs=len(subs), covered=cov, refs=[dict(r, subs=sorted(r["subs"])) for r in refs],
                                   cands=cands, ocr_dropped=n_drop, band_lowcov=n_lowcov, per_variant=[len(x) for x in per], hearers=len(hearers)),
                              ensure_ascii=False, indent=1), encoding="utf-8")
    if a.sheet and cands:
        sheet(cands, m, work / "band", work / "sheet", run_ocr(work / "band") if m else None, frame_dir=work / "frame")
    for c in sorted(cands, key=lambda c: (c["rank"], c["t"])):
        print(f'{fmt_t(c["t"])} {c["kind"]:7s} {c["tag"]:7s} [{c["said"] or ""}] -> [{c["ref"]}]{" (OCR불안정)" if c["unstable"] else ""}{" (숨은 자막)" if c.get("hidden") else ""}'
              f'{" src=" + ",".join(c["src"]) if c.get("src") else ""}'
              f' | {c["sub_text"]} => {c["fix"]}')
    print(f"subs {len(subs)}, 원본 자막 대조 {cov} ({cov / max(len(subs), 1):.0%}), 읽기별 후보 {[len(x) for x in per]},"
          f" 세 읽기 모두 다른 후보 {n_band} (OCR 오독으로 거른 {n_drop}, 대조 {BAND_MIN_COVER:.0%} 미만이라 버린 {n_lowcov}), 원고 없는 대조 후보 {len(cands) - n_band} (받아쓰기 {len(hearers)}개) -> {out}")


if __name__ == "__main__":
    main()
