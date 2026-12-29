"""소리 편집점 검사 (말끝 잘림 · 앞말 조각 · 첫소리 잘림) — 원본 파형으로 판정하고 고칠 원본 초를 제안한다. 읽기만 한다.

왜: 편집 목록의 원본 초를 받아쓰기(Whisper) 단어 끝에서 바로 쓰면 실제 소리는 중앙값 0.31초 늦게 끝나 어미가 잘린다
    (research/findings/2026-12-23_cut_audit.md, 5편 high 44건). 완성본만 보는 급단절 검사(vlab QC-001)는 페이드·배경음악 때문에
    이것을 0건 잡는다 → 원본 소리로 잰다.

입력 (어댑터가 모두 같은 클립 목록으로 바꾼다: dict(sec, key, src=원본 경로, a=원본 시작 초, b=원본 끝 초, T=완성본 시작 초))
  - from_jobs(job_dir)        AI윙스랩 하루 편집 시스템: <시스템>/jobs/<날짜>/build/{hook,intro,body,outro}/{audio,props}.json
                              (edit.py → ed/lay 가 만드는 것. clips[src,srcStart,start,dur], 원본 = <시스템>/../원본/<catalog path>)
  - from_build(build_dir, sections, srcmap|src_dir)
                              인터뷰 편집 프로그램(ai-wings-interview-edit, studio.py): work/build/<구간>/{audio,props}.json,
                              src 이름("본론.mp4", "s3_본론.mp4") → 원본 경로는 srcmap JSON 또는 src_dir 아래 같은 이름. .wav(질문 음성) 클립은 건너뛴다.
  - from_edl(path)            일반 JSON: {"clips":[{"src":"a.mp4","in":1.0,"out":3.5}, ...]} 또는 [["a.mp4",1.0,3.5], ...]
                              (src 상대 경로는 JSON 파일 기준). 렌더 전 검사용 최소 형식.
출력: audit() → dict(cuts=[이음마다 out(앞 클립 끝)·in(뒤 클립 시작) 판정], end=마지막 클립 끝 판정, final=완성본 검사(있으면))
  판정 sev: high / medium / low / ok, mode: 나감 A=말끝 잘림 B=다음 말 조각을 물고 나감 / 들어옴 A=첫소리 잘림 B=앞말 조각
       C=조용한 틈에서 들어왔지만 첫 말 덩어리가 앞 문장의 끝말(짧은 말 + 긴 쉼)
  head(12-29 qc5, judge_head): 들어옴 머리 — M = 시작이 단어 안 틈(첫 음절 뒤)에 걸려 첫 음절이 잘림, T = 시작이 앞 단어 끝 음절 사이 틈에 걸려
       앞 단어 꼬리('…게요')가 남고 쉼 뒤에 첫말이 옴. judge_in 은 둘 다 '조용한 틈에서 들어옴'(ok/low)으로 본다. it["head"], worst 에 들어감.
       ed.snap 은 judge_in·judge_out 만 쓰므로 편집 동작은 안 바뀐다. suggest() 에도 안 넣음(사람 확인). 끄기 CUTAUDIT_HEAD=0.
  high 기준(12-29 추가): 나감 = 끝 뒤로 이어지는 말소리(cut) 0.2초 이상, 들어옴 = 앞말 조각(frag) 0.2초 이상 또는 C + 받아쓰기 문장 끝 부호.
  fix: 고칠 원본 초. 나감 = 소리가 바닥에 닿은 때 + 0.03초(바로 뒤에 말이 또 이어지면 그 말이 끝나는 바닥까지, 2초 넘으면 None),
       나감 B = 다음 말 시작 0.03초 앞(마지막 클립이거나 받아쓰기상 그 단어가 클립 안이면 B 대신 늘림).
       들어옴 B·C = 다음 말 커지기 0.10초 전(쉼 시작 +0.03 보다 앞으로는 안 감), 들어옴 A = 그 음절이 커지기 시작한 때 − 0.02초.
설정(모듈 상수): SR 16000, 10ms 칸. 바닥 thr = max(말소리(90퍼센타일) − 35dB, 5퍼센타일 + 6dB).
적용 조건: 사람 말 원본(인터뷰·강의). 원본 소리 파일이 있어야 한다. GPU 필요 없음(받아쓰기 --asr 는 선택, CPU faster-whisper).
  쓰지 말 것: 배경음악이 깔린 원본(바닥이 안 내려감 → 나감 tail 이 0.6 상한에 걸림), 원본 자체에 컷이 많은 화면녹화 구간.
사용 예
  렌더 전:  python analyze/cutaudit.py jobs  "D:/AI윙스랩_새소스/시스템/jobs/2026-12-23"
  렌더 후:  python analyze/cutaudit.py jobs  <job_dir> --final <완성.mp4>       (완성본 이음 크기·클릭·목록-완성본 어긋남 lag 추가)
  인터뷰:   python analyze/cutaudit.py build <work/build> --sections hook,intro,body,outro --src-map srcmap.json
  일반:     python analyze/cutaudit.py edl edl.json [--final out.mp4] [--json 결과.json] [--asr]
  코드:     from cutaudit import from_jobs, audit; r = audit(from_jobs(p)); [c for c in r["cuts"] if c["worst"] in ("high","medium")]
테스트: python tests/test_cutaudit.py  (합성 신호 정답 + 어댑터 + 렌더 후 검사 + judge_head 합성 M·T. CUTAUDIT_SYS·CUTAUDIT_TRUTH 를 주면 12-23~27 5편 실측 일치율,
        CUTAUDIT_SYS 만 있어도 공개 농수산 후킹 T 3곳)
  judge_head 실측(qc5, 빌드 3판 cut start 1464곳 + 공개 7편 클립 머리 Whisper 216곳): 보고 14곳 모두 맞음(T 7·M 4 + 7차 남은 T 3),
  문턱 여럿(숨 꼭대기 −20dB·덩어리 0.05초·또렷한 말소리)은 오탐 3곳을 보고 정함 → 같은 표본 수치는 낙관적. 자세히: night1229/qc5/findings.md.
  배경음악 원본(12-16 계열)은 쉼이 안 내려가 판정 안 됨(놓침 쪽).
판정 규칙 출처: cut-1223 의 cutaudit.py 를 옮기고, 들어옴 쉼에 보조 문턱(CUTAUDIT_SOFT, 말소리 −20dB 0.08초)을 더함.
  사람 정답 51곳: medium 이상 51/51, 고칠 값 ±0.05초 48/51 (research/findings/2026-12-23_cutaudit_tool.md).
  12-29 고침(research/findings/2026-12-29_cut_misses.md): 여행 4편에서 놓친 말끝 잘림(lx 가 음절 사이 틈이라 low), 제안 값이 단어 사이 틈,
  끝 B 를 줄이라는 제안, 들어옴 A 가 앞 문장 끝말을 끌어들이는 제안(3곳 적용돼 조각이 나감)을 고침. 사람 정답 51/51, ±0.05초 49/51.
"""
import json, os, pathlib, re, subprocess, sys
import numpy as np

SR = 16000
SECS = ["hook", "intro", "body", "outro"]
SOFT = float(os.environ.get("CUTAUDIT_SOFT", 20))   # 들어옴 쉼 보조 문턱(말소리 기준 dB 아래)
SEV = {"ok": 0, "low": 1, "medium": 2, "high": 3}
FINAL = lambda w: bool(re.search(r"[.?!]$", w.strip()) or re.search(r"(다|요|죠)$", re.sub(r"[^0-9A-Za-z가-힣]", "", w)))   # 받아쓰기 문장 끝말(…다·…요·…죠·부호)
HEAD = os.environ.get("CUTAUDIT_HEAD", "1") != "0"   # 들어옴 머리 검사(judge_head: M 첫 음절 잘림·T 앞 단어 꼬리) 끄기 = 0
# qc6 손질(환경 변수로 원래 값 되돌릴 수 있음): M 조용함 문턱·길이, T 쉼 최소, T3 덩어리 최대, T3 가로지름 여유, T1 덩어리 초과 시 T2/T3 로 넘김
MQ = float(os.environ.get("CUTAUDIT_MQ", 35)); MQR = int(os.environ.get("CUTAUDIT_MQR", 20))
TP1 = float(os.environ.get("CUTAUDIT_TP1", .25)); TP23 = float(os.environ.get("CUTAUDIT_TP23", .2))
TBMAX = float(os.environ.get("CUTAUDIT_TBMAX", .8)); XM = float(os.environ.get("CUTAUDIT_XM", .1)); T1FALL = os.environ.get("CUTAUDIT_T1FALL", "1") == "1"


def pcm(path, sr=SR):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32)


def db10(x, sr=SR):
    h = sr // 100
    p = (x[:len(x) // h * h].reshape(-1, h).astype(np.float64) ** 2).mean(1) + 1e-12
    return 10 * np.log10(p)


def load_words(stt):
    """AI윙스랩 stt/<키>.json ([{words:[{w,s,e}]}]) → 단어 목록. 없으면 []"""
    p = pathlib.Path(stt) if stt else None
    if not p or not p.exists(): return []
    return [dict(w=w["w"].strip(), s=w["s"], e=w["e"]) for s in json.loads(p.read_text(encoding="utf-8")) for w in s.get("words", []) if w["w"].strip()]


class Src:
    """원본 소리 10ms dB 줄. x = 경로 또는 16kHz float 배열"""
    def __init__(self, x, words=()):
        self.path = None if isinstance(x, np.ndarray) else str(x)
        self.x = x if isinstance(x, np.ndarray) else pcm(x)
        self.lv = db10(self.x)
        self.top = float(np.percentile(self.lv, 90)); self.floor = float(np.percentile(self.lv, 5))
        self.thr = max(self.top - 35, self.floor + 6)   # 말소리 −35dB, 잡음 바닥이 높으면 바닥+6
        self.words = list(words)

    def mean(self, a, b):
        i, j = max(0, round(a * 100)), max(round(a * 100) + 1, round(b * 100))
        return float(10 * np.log10(np.mean(10 ** (self.lv[i:j] / 10)) + 1e-12))

    def word_at(self, t, pad=0.02):
        return next((w for w in self.words if w["s"] < t - pad and w["e"] > t + pad), None)

    def last_before(self, t):
        ws = [w for w in self.words if w["s"] < t]; return ws[-1] if ws else None

    def first_after(self, t):
        return next((w for w in self.words if w["e"] > t), None)


def run_below(lv, i0, i1, q, run=3):
    """i0 에서 i1 쪽으로(앞이나 뒤로) 가며 lv 가 q 아래인 칸이 run 개 이어지는 첫 자리(칸 번호), 없으면 None"""
    step = 1 if i1 >= i0 else -1
    for k in range(i0, i1, step):
        seg = lv[k:k + run] if step > 0 else lv[k - run + 1:k + 1]
        if len(seg) == run and (seg < q).all(): return k
    return None


def speech_run(lv, i, q, lead=3, gap=3, lim=150):
    """i 에서 lead 칸 안에 lv >= q 소리가 시작되면, gap 칸 넘는 틈이 나올 때까지 이어진 길이(칸). 없으면 0"""
    n = min(len(lv), i + lim); k = next((k for k in range(i, min(n, i + lead)) if lv[k] >= q), None)
    if k is None: return 0
    last = j = k
    while j < n and j - last <= gap:
        if lv[j] >= q: last = j
        j += 1
    return last + 1 - i


def walk_floor(src, f, x, lim=2.0):
    """고칠 끝 f 바로 뒤(0.03초 안)에서 말소리(말소리 −25dB 위)가 0.1초 넘게 이어지면 f 는 단어 사이 짧은 틈이다
    → 그 말이 끝나고 바닥(thr 0.05초)에 닿는 다음 자리 + 0.03 으로 옮긴다. x 에서 lim 초 넘게 가야 하면 None(사람 확인).
    (12-26 본론4 578.0: 첫 제안 578.08 은 '확인한|숫자만' 사이 0.05초 틈 → 실제 문장 끝 579.65)"""
    lv, n = src.lv, len(src.lv)
    for _ in range(8):
        j = round(f * 100)
        if j >= n - 2 or speech_run(lv, j, src.top - 25) < 10 or lv[j:j + 15].max() < src.top - 12: return f   # 다시 이어지는 소리에 또렷한 음절(−12dB)이 없으면 숨·방 소음(12-27 29.133)
        q = [run_below(lv, j, min(n, round((x + lim) * 100)), src.thr, 5), run_below(lv, j, min(n, round((x + lim) * 100)), src.top - 30, 10)]
        q = min((v for v in q if v is not None), default=None)   # 바닥 0.05초 또는 방 소음 낀 쉼(말소리 −30dB 아래 0.1초) 중 먼저
        if q is None: return None
        f = round(q / 100 + .03, 2)
    return None


def judge_out(src, x, end=False):
    """나가는 점 x (앞 클립의 원본 끝). chop = x 때 크기보다 12dB 작아지기까지(음절 끝), tail = 바닥(thr)까지,
    cut = x 에서 바로 이어지는 말소리(말소리 −25dB 위, 0.03초 틈 허용) 길이 = 잘려 나간 소리.
    고칠 시각 = tail(0.6초 안) + 0.03, 없으면 chop + 0.03 (실측 5편에서 '다음 말 직전' 대안보다 사람 값에 더 가까웠다).
    그 자리 바로 뒤에 말이 또 이어지면(단어 사이 짧은 틈) walk_floor 로 말이 실제로 끝나는 바닥까지 옮긴다.
    x 앞 0.4초 안에 0.08초 넘는 쉼이 있고 x 가 말소리면 x 의 소리는 다음 문장 첫머리(조각) → mode=B, 고칠 시각 = 다음 말 시작 0.03초 앞(앞으로 당김).
    단 마지막 클립(end)이거나 받아쓰기상 그 단어가 클립 안(단어 가운데 < x)이면 의도한 말이다 → 당기지 않고 늘린다(mode A)
    (12-26·12-28 outro 31.233 '감사합니다': 옛 규칙은 31.22 로 줄이라고 했다)."""
    lv, top = src.lv, src.top; i = round(x * 100); n = len(lv)
    if i >= n - 2: return dict(sev="ok", mode="", fix=None, note="원본 끝")   # 더 늘릴 소리가 없음
    lx = src.mean(x - .03, x) - top
    e = run_below(lv, i, min(n, i + 100), max(lx + top - 12, top - 30), 2); chop = (e - i) / 100 if e is not None else 1.0
    q = run_below(lv, i, min(n, i + 60), src.thr, 5)
    if q is None and end: q = run_below(lv, i, min(n, i + 150), src.thr, 5)   # 마지막 클립: 뒤에 이을 말이 없으니 바닥까지 끝까지 본다
    tail = (q - i) / 100 if q is not None else .6
    cut = speech_run(lv, i, top - 25) / 100 if not (lv[max(0, i - 5):i] < src.thr).all() else 0.0   # x 앞 0.05초가 바닥이면 쉼에서 자른 것(뒤 소리는 다음 말)
    p = run_below(lv, i - 1, max(8, i - 40), src.thr, 8)   # x 앞 진짜 쉼(0.08초)
    w = src.word_at(x); lw = src.last_before(x)
    meant = end or (lw is not None and (lw["s"] + lw["e"]) / 2 < x)
    mode = "B" if p is not None and lx >= -20 and not meant else "A"
    if (lx >= -15 and chop >= .05) or cut >= .2: sev = "high"   # 끝에서 잘린 말소리 0.2초 이상 = high (여행 편 실측: 자른 자리가 음절 사이 −26dB 틈이라 lx 로는 low, 뒤로 0.47초 말이 잘림)
    elif lx >= -25 and (tail >= .06 or chop >= .03): sev = "medium"
    elif lx >= -30 and tail >= .03: sev = "low"
    else: sev = "ok"
    fix = None
    if sev != "ok":
        if mode == "B": fix = round(p / 100 - .02, 2)   # p = 쉼의 마지막 칸 → 다음 말 시작 0.03초 앞 (옛 값 p+0.05 는 다음 말 첫머리 0.04초를 남겼다: outro 31.22)
        else:
            fix = round(min(n / 100, x + (tail if tail < .6 or end else chop) + .03), 2)
            if sev in ("high", "medium"): fix = walk_floor(src, fix, x)
    return dict(lx=round(lx, 1), mode=mode, chop=chop, tail=tail, cut=cut, fix=fix, word=w and w["w"], last=lw and lw["w"], sev=sev)


def tail_word(src, i):
    """y(칸 i) 가 조용한 틈일 때: 0.3초 안에 시작하는 첫 말 덩어리가 앞 문장 끝말인지. 조건(파형): 덩어리 ≤ 0.8초,
    덩어리 앞 원본 쉼(말소리 −30dB 아래) ≤ 0.2초, 뒤 쉼 ≥ 0.5초이고 앞 쉼의 2.5배 이상. 받아쓰기에 문장 끝 부호(. ? !) 단어가
    그 덩어리 자리(시작 −0.1초 ~ 끝 +0.2초, 받아쓰기가 이른 쪽으로 틀리는 것 감안)에 끝나면 stt=True.
    (여행 편 실측: 앞말 뒤 0.11초 쉼 → 앞 문장 끝말 0.63초 → 0.7초 쉼. 렌더 전 제안(옛 A)이 시작을 0.35초 당겨 이 끝말이 들어옴)
    shortcut: 파형만으로는 '네, …' 같은 짧은 첫말과 구분이 안 된다 → stt 근거 없으면 medium(사람 확인)."""
    lv, top, n = src.lv, src.top, len(src.lv)
    o = next((k for k in range(i, min(n, i + 30)) if lv[k] > top - 20), None)
    if o is None: return None
    b = o - 1
    while b > max(0, o - 100) and lv[b] < top - 30: b -= 1
    gb = (o - 1 - b) / 100
    q = run_below(lv, o, min(n, o + 100), src.thr, 8)
    if q is None: q = run_below(lv, o, min(n, o + 100), top - SOFT, 8)
    if q is None or gb > .2: return None
    k2 = next((k for k in range(q, min(n, q + 300)) if (lv[k:k + 3] > top - 30).all()), None)
    ga = (k2 - q) / 100 if k2 is not None else 3.0
    seg = (q - o) / 100
    if seg > .8 or ga < .5 or ga < 2.5 * gb: return None   # 뒤 쉼: 맞은 3곳 0.86~1.08초, 문장 안 쉼(오탐 3곳 '세 번째,' '이 한 건이' '트립닷컴은') 0.31~0.39초
    stt = any(w["w"][-1:] in ".?!" and o / 100 - .1 <= w["e"] <= q / 100 + .2 for w in src.words)
    fix = round(max(q / 100 + .03, (k2 / 100 if k2 is not None else q / 100 + .3) - .10), 2)
    return dict(seg=seg, gb=gb, ga=ga, stt=stt, fix=fix)


def judge_in(src, y):
    """들어오는 점 y (뒤 클립의 원본 시작). A(첫소리 잘림): y 에서 이미 소리 중이고 바로 뒤에 진짜 쉼이 없음 → lost = y 때 크기보다
    12dB 작았던 마지막 때까지. B(앞말 조각): y 뒤 0.4초 안에 진짜 쉼(바닥 0.08초)이 있고 그 뒤 다시 말함 → frag = 쉼 시작까지."""
    if y <= .05: return dict(sev="ok", mode="", fix=None, note="원본 시작")
    lv, top = src.lv, src.top; i = round(y * 100)
    lp = src.mean(y - .03, y) - top; ly = src.mean(y, y + .03) - top
    q = run_below(lv, i, i + 40, src.thr, 8)
    if q is None:   # 방 소음·숨 때문에 바닥까지 안 내려가는 쉼(말소리 −SOFT dB 아래 0.08초)도 쉼으로 본다 (12-25 275.0, 12-26 162.8, 12-27 29.133)
        q = run_below(lv, i, i + 40, top - SOFT, 8)
    rise = q is not None and (lv[q:q + 80] > top - 20).any()
    if q is not None and not rise and lp >= -25:   # y 가 말 한가운데이고 곧 쉼 → 뒤 말이 작거나 늦게 와도(1.5초 안 −30dB) 앞말 조각 (옛 규칙은 A 로 보고 0.35초 앞으로 당겨 앞 문장 끝말을 끌어들였다)
        rise = speech_run(lv, q + 8, top - 30, lead=150) >= 5
    frag = (q - i) / 100 if q is not None else None
    s = run_below(lv, i - 1, max(2, i - 50), max(ly + top - 12, top - 30), 2); lost = (i - 1 - s) / 100 if s is not None else .5
    c = tail_word(src, i) if ly <= -20 or lp <= -25 else None   # 조용한 틈이나 말 시작 바로 앞에서 들어옴
    if ly <= -20 and not c:   # 들어오는 자리가 이미 조용한 틈
        mode, sev, fix = "", "low" if lp >= -20 else "ok", None
    elif ly > -20 and rise and frag >= .03:
        mode = "B"; sev = "high" if (ly >= -15 and frag >= .08) or frag >= .2 else "medium" if frag >= .04 else "low"
        e = next((k for k in range(q, min(len(lv), q + 80)) if lv[k] > top - 20), None)   # 다음 말 시작
        if e is None: e = next((k for k in range(q + 8, min(len(lv), q + 150)) if (lv[k:k + 3] > top - 30).all()), q)
        fix = round(max(q / 100 + .03, e / 100 - .10), 2)   # 다음 말 0.1초 앞(쉼은 남긴다)
    elif c:   # 첫 말이 앞 문장의 끝말(짧은 말 + 뒤에 긴 쉼, 앞 쉼은 짧음). 받아쓰기 문장 끝 부호가 있으면 high
        mode, frag, fix = "C", c["seg"], c["fix"]; sev = "high" if c["stt"] else "medium"
    elif lp >= -25 and lost >= .03:
        mode = "A"; sev = "high" if lp >= -15 and lost >= .05 else "medium"
        fix = round(max(0, y - lost - .02), 2)
    else:
        mode, sev, fix = "", "ok", None
    w = src.word_at(y)
    return dict(lp=round(lp, 1), ly=round(ly, 1), mode=mode, frag=frag, lost=lost, fix=fix, word=w and w["w"], first=(src.first_after(y) or {}).get("w"), sev=sev)


def gap_onset(src, y, lag):
    """M(첫 음절 잘림, 틈 건너): 시작 y 가 한 단어 안 짧은 틈(첫 음절 뒤)에 있으면 그 음절 시작 초, 아니면 None.
    judge_in 은 틈(ly ≤ −20)에서 들어오면 ok/low 라 못 잡는다(rebase 3차 P1. 실측 사례는 미공개 편이라 qc5/check_upcoming.py 에만 둠).
    조건(rebase 시스템 ed.gap_onset 과 같은 값 + 덩어리 꼭대기 −20dB 위): y 앞 0.12초 안에 말소리(−25dB 위)가 끝나고, 거슬러 0.2초 넘는 조용함(−35dB 아래) 뒤에 시작한
    소리 덩어리가 0.45초 이하·말소리 0.05초 이상, 받아쓰기 단어 하나(실제 = stt + lag)가 그 소리 시작과 y 뒤 0.1초를 함께 덮음(같은 단어)."""
    lv, top, i = src.lv, src.top, round(y * 100)
    f1 = next((k for k in range(i - 1, i - 13, -1) if 0 <= k < len(lv) and lv[k] > top - 25), None)
    if f1 is None: return None
    k, quiet = f1, 0
    while k > max(0, f1 - 66) and quiet < MQR:
        k -= 1; quiet = quiet + 1 if lv[k] < top - MQ else 0
    if quiet < MQR: return None
    f0 = k + quiet
    if (f1 - f0) / 100 > .45 or (lv[f0:f1 + 1] > top - 25).sum() < 5: return None   # 0.05초 미만 = 딸깍·입소리
    if lv[f0:f1 + 1].max() < top - 20: return None   # qc5 추가(ed 에는 없음): 큰 숨소리(꼭대기 −23.5dB) 를 첫 음절로 본 오탐 1곳을 거름. 실제 첫 음절 4곳은 꼭대기 −11dB 이상
    a = f0 / 100
    if not any(w["s"] + lag <= a + .05 and w["e"] + lag >= y + .1 for w in src.words): return None
    return a


def judge_head(src, y, lag=None):
    """들어옴 머리 검사(12-29 qc5). judge_in 과 따로 둔다 — ed.snap 은 judge_in 만 쓰므로 편집 동작은 안 바뀐다.
    M = 시작이 단어 안 틈(첫 음절 뒤)에 걸려 첫 음절이 잘림(gap_onset). fix = 음절 시작 − 0.03. high.
    T = 시작이 앞 단어 끝 음절 사이 작은 틈(ly ≤ −20, 바로 앞 lp ≥ −20)에 걸려 앞 단어 꼬리('…게요')가 클립 머리에 남고, 꼬리 뒤 쉼을 지나 진짜 첫말이 옴.
        judge_in 은 이것을 '조용한 틈에서 들어옴'(low) 으로 본다(농수산 후킹 655.2·595.0·460.133, rebase 7차 '자막 없는 꼬리').
        조건: y 뒤 0.08초 안에 소리(말소리 −20dB 위)가 다시 시작, 그 덩어리 ≤ 0.5초, 뒤 쉼(−20dB 아래) ≥ 0.25초이고 덩어리보다 김.
        받아쓰기 단어가 y 를 가로지르고(stt+lag 시작 < y−0.03) 쉼 뒤 첫말 +0.1초 전에 끝나면 high(앞 단어 꼬리 확인), 아니면 medium.  (how='음절 사이')
        T 넓힘(how='낱말'·'말 가운데', 받아쓰기 근거가 있을 때만 high, 없으면 ok):
          낱말 = y 가 앞말 뒤 0.2초 안 틈이고 그 뒤 낱말 하나(0.05~0.8초)가 통째로 앞 문장 끝말. judge_in C 는 쉼에 방 소음이 있으면 못 잡는다.
          말 가운데 = y 가 말소리 안(ly > −20)이고 y 를 가로지르는 단어가 있으며 0.41~0.8초 뒤에야 문장이 끝남(0.4초 안 쉼은 judge_in B 몫).
          공통: 뒤 쉼 ≥ 0.3초, 덩어리에 또렷한 말소리(−15dB 위) 0.05초 이상, 문장 끝말 stt 단어(…다·…요·…죠·부호)의 끝(+lag)이 덩어리 끝 −0.25~+0.15초.
        fix = 첫말 0.10초 전(쉼 시작 +0.03 보다 앞으로는 안 감).
    lag = 받아쓰기 어긋남(None 이면 ghostqc.lag_at). 원본 끝 쪽 검사는 judge_out 몫.
    적용 조건: judge_in 과 같음. 배경음악 원본(쉼이 −20dB 아래로 안 내려감)에서는 T 가 거의 안 걸리고 M 은 조용함 조건 때문에 안 걸린다 = 놓침 쪽."""
    if y <= .05: return dict(sev="ok", mode="", fix=None)
    if lag is None:
        import ghostqc; lag = ghostqc.lag_at(src, y)
    lv, top, n, i = src.lv, src.top, len(src.lv), round(y * 100)
    g = gap_onset(src, y, lag)
    if g is not None:
        w = next((w for w in src.words if w["s"] + lag <= g + .05 and w["e"] + lag >= y + .1), None)
        return dict(mode="M", sev="high", fix=round(max(0, g - .03), 2), lost=round(y - g, 2), word=w and w["w"])
    lp = src.mean(y - .03, y) - top; ly = src.mean(y, y + .03) - top
    ok = dict(sev="ok", mode="", fix=None, lp=round(lp, 1), ly=round(ly, 1))
    after = lambda q: next((k for k in range(q, min(n, q + 300)) if (lv[k:k + 3] > top - 20).all()), None)   # 쉼 뒤 첫말
    if ly <= -20 and lp >= -20:   # T1: 앞 단어 음절 사이 틈에서 시작, 그 단어 끝 음절이 머리에 남음
        r = next((k for k in range(i, min(n, i + 8)) if lv[k] > top - 20), None)
        q = run_below(lv, r, min(n, r + 60), top - SOFT, 8) if r is not None else None
        if q is None: return ok
        k2 = after(q); blob, pause = (q - i) / 100, ((k2 if k2 is not None else q + 300) - q) / 100
        if blob > .5 and T1FALL: pass   # qc6: 0.5초 넘는 꼬리(문장 끝말 통째)는 아래 T2/T3 로(S090 '있습니다.')
        elif blob > .5 or blob < .05 or pause < TP1 or pause <= blob:   # 0.05초 미만 = 딸깍·숨(공개 12-21-19 968.333 0.01초 오탐)
            return ok | dict(blob=blob, pause=pause)
        else:
            on = (k2 if k2 is not None else q + 30) / 100
            w = next((w for w in src.words if w["s"] + lag < y - .03 and y < w["e"] + lag <= on + .1), None)
            return dict(mode="T", sev="high" if w else "medium", fix=round(max(q / 100 + .03, on - .10), 2), lp=round(lp, 1), ly=round(ly, 1),
                        blob=blob, pause=pause, word=w and w["w"], how="음절 사이")
    # T2: 앞말에 0.2초 안으로 붙은 문장 끝 낱말 하나가 통째로 머리에 옴(쉼이 방 소음이라 judge_in C 가 못 잡음, 공개 12-25-19 676.6 '켜두세요')
    # T3: 말 한가운데서 시작했는데 0.4~0.8초 뒤에야 문장이 끝나고 쉼(judge_in B 는 0.4초 안 쉼만 봄 → A 로 보고 앞으로 당기라 함, 공개 12-25-19 476.567 '고르시면 됩니다')
    # 둘 다 받아쓰기 문장 끝말이 덩어리 끝에 맞아야 함(파형만으로는 '네, …' 같은 짧은 첫말과 못 가름) → high, 아니면 ok
    if ly <= -20 and not (T1FALL and lp >= -20):
        r = next((k for k in range(i, min(n, i + 20)) if lv[k] > top - 20), None)
        if r is None or not (lv[max(0, r - 20):max(0, r - 3)] > top - 20).any(): return ok   # 앞말이 0.2초 안에 없으면 새 문장 시작
        how, lo = "낱말", .05
    else:
        r, how, lo = i, "말 가운데", .41
        if not any(w["s"] + lag < y + XM and w["e"] + lag > y + .03 for w in src.words): return ok
    q = run_below(lv, r, min(n, r + round(TBMAX * 100) + 5), top - SOFT, 8)   # qc6: 찾는 창을 덩어리 최대에 맞춤(원래 0.8초 고정)
    if q is None: return ok
    k2 = after(q); blob, pause = (q - i) / 100, ((k2 if k2 is not None else q + 300) - q) / 100
    if not (lo <= blob <= TBMAX) or pause < TP23 or (lv[r:q] > top - 15).sum() < 5: return ok | dict(blob=blob, pause=pause)   # 또렷한 말소리 0.05초 미만 = 숨·잡음(공개 12-27-19 687.6, Whisper 머리 '자' 만 들림)
    fw = next((w for w in src.words if FINAL(w["w"]) and w["s"] + lag < q / 100 and q / 100 - .25 <= w["e"] + lag <= q / 100 + .15 and w["e"] + lag > y + .05), None)
    if fw is None: return ok | dict(blob=blob, pause=pause)
    on = (k2 if k2 is not None else q + 30) / 100
    return dict(mode="T", sev="high", fix=round(max(q / 100 + .03, on - .10), 2), lp=round(lp, 1), ly=round(ly, 1), blob=blob, pause=pause, word=fw["w"], how=how)


def click(fx, T, sr=48000):
    """편집점 ±3ms 안 표본 차이 최대 / ±200ms 표본 차이 99퍼센타일 (1 넘으면 '딱' 의심)"""
    i = round(T * sr); a = np.abs(np.diff(fx[max(0, i - sr // 5):i + sr // 5]))
    if len(a) < 100: return 0.0
    c = len(a) // 2; near = a[max(0, c - 144):c + 144].max(); base = np.percentile(a, 99) + 1e-9
    return round(float(near / base), 2)


def lag(flv, slv, T, a, dur, span=3.0, maxlag=25):
    """완성본이 편집 목록대로 이어졌는지: 클립 첫 span 초의 10ms 크기 줄을 원본과 맞춰 본 어긋남(초, +면 완성본이 늦음).
    말이 거의 없는 구간(표준편차 < 3dB)은 None. shortcut: 배경음악이 말보다 크면 틀릴 수 있다, 그때는 corr 값을 같이 본다."""
    n = int(min(span, dur - .1) * 100)
    i, j = round(a * 100), round(T * 100)
    if n < 50 or i + n > len(slv) or j + n + maxlag > len(flv): return None, None
    s = np.maximum(slv[i:i + n], slv[i:i + n].max() - 40)
    if s.std() < 3: return None, None
    best = max((float(np.corrcoef(s, np.maximum(flv[j + d:j + d + n], flv[j + d:j + d + n].max() - 40))[0, 1]), d) for d in range(max(-maxlag, -j), maxlag + 1))
    return best[1] / 100, round(best[0], 2)


# ---------------- 어댑터: 모두 [dict(sec, key, src, a, b, T)] 를 돌려준다 ----------------

def _build_clips(build_dir, sections, resolve):
    out, off = [], 0.0
    for sec in sections:
        d = pathlib.Path(build_dir) / sec
        if not (d / "audio.json").exists(): continue
        A = json.loads((d / "audio.json").read_text(encoding="utf-8"))
        P = json.loads((d / "props.json").read_text(encoding="utf-8")) if (d / "props.json").exists() else {}
        for c in sorted(A["clips"], key=lambda c: c["start"]):
            path = resolve(c["src"])
            if path is None: continue   # 질문 음성(.wav) 등 원본이 아닌 소리
            out.append(dict(sec=sec, key=c["src"], src=str(path), a=float(c["srcStart"]), b=float(c["srcStart"] + c["dur"]), T=round(off + c["start"], 3)))
        off += P["durationInFrames"] / P.get("fps", 30) if P else max(c["start"] + c["dur"] for c in A["clips"])
    return out


def from_jobs(job_dir, sysdir=None, sections=SECS):
    """AI윙스랩 시스템 jobs/<날짜>. 원본 = <시스템>/../원본/<catalog path>, 받아쓰기 = <시스템>/stt/<키>.json (라벨용)"""
    job = pathlib.Path(job_dir); sysdir = pathlib.Path(sysdir or job.parents[1])
    cat = {e["key"]: e for e in json.loads((sysdir / "catalog.json").read_text(encoding="utf-8"))}
    root = sysdir.parent / "원본"
    clips = _build_clips(job / "build", sections, lambda s: root / cat[s[:-4]]["path"] if s[:-4] in cat else None)
    for c in clips: c["key"] = c["key"][:-4]; c["stt"] = str(sysdir / "stt" / f"{c['key']}.json")
    return clips


def from_build(build_dir, sections, srcmap=None, src_dir=None):
    """인터뷰 편집 프로그램 work/build. srcmap = {이름: 경로} dict 또는 JSON 파일, 없으면 src_dir 아래 같은 파일 이름(첫 번째).
    이름 앞 's<숫자>_'(studio.py 접두사)는 떼고 찾는다. .wav 는 질문 음성이라 건너뛴다."""
    m = json.loads(pathlib.Path(srcmap).read_text(encoding="utf-8")) if isinstance(srcmap, (str, pathlib.Path)) else (srcmap or {})

    def resolve(name):
        if name.lower().endswith(".wav"): return None
        for n in (name, re.sub(r"^s\d+_", "", name)):
            if n in m: return pathlib.Path(m[n])
            if src_dir:
                f = next(pathlib.Path(src_dir).rglob(n), None)
                if f: return f
        raise FileNotFoundError(f"원본을 못 찾음: {name} (--src-map 에 넣으세요)")
    return _build_clips(build_dir, sections, resolve)


def from_edl(path):
    """{"clips":[{"src","in","out"[,"sec"]}]} 또는 [[src, in, out], ...]. T 는 클립 길이를 차례로 더한 값"""
    p = pathlib.Path(path); d = json.loads(p.read_text(encoding="utf-8"))
    rows = d["clips"] if isinstance(d, dict) else d
    out, T = [], 0.0
    for r in rows:
        s, a, b = (r["src"], r["in"], r["out"]) if isinstance(r, dict) else r
        if b <= a: raise ValueError(f"끝이 시작보다 앞: {r}")
        f = pathlib.Path(s); f = f if f.is_absolute() else p.parent / f
        out.append(dict(sec=r.get("sec", "") if isinstance(r, dict) else "", key=f.stem, src=str(f), a=float(a), b=float(b), T=round(T, 3)))
        T += b - a
    return out


# ---------------- 검사 ----------------

def audit(clips, final=None, srcs=None):
    """clips(어댑터 출력) → 이음마다 판정. final(완성 mp4) 을 주면 렌더 후 검사(이음 앞뒤 60ms 크기, 클릭, lag)도 붙인다.
    같은 원본·이어지는 구간(앞 끝 = 뒤 시작 ±0.05)은 진짜 컷이 아니므로 contiguous=True, 판정 안 함."""
    srcs = {} if srcs is None else srcs
    S = lambda c: srcs.get(c["src"]) or srcs.setdefault(c["src"], Src(c["src"], load_words(c.get("stt"))))
    if final:
        f16 = pcm(final); flv = db10(f16); ftop = float(np.percentile(flv, 90)); f48 = pcm(final, 48000)
        def fmean(a, b):
            v = flv[max(0, round(a * 100)):max(round(a * 100) + 1, round(b * 100))]
            return round(float(10 * np.log10(np.mean(10 ** (v / 10)) + 1e-12)) - ftop, 1) if len(v) else None
    cuts = []
    for k, c in enumerate(clips):
        prev = clips[k - 1] if k else None
        it = dict(sec=c["sec"], T=c["T"], in_key=c["key"], in_y=round(c["a"], 3))
        if prev:
            it.update(out_key=prev["key"], out_x=round(prev["b"], 3), contiguous=prev["src"] == c["src"] and abs(prev["b"] - c["a"]) < .05)
            if not it["contiguous"]: it["out"] = judge_out(S(prev), prev["b"])
        if not it.get("contiguous"):
            it["in"] = judge_in(S(c), c["a"])
            if HEAD: it["head"] = judge_head(S(c), c["a"])
        it["worst"] = max((it.get(s, {}).get("sev", "ok") for s in ("out", "in", "head")), key=SEV.get)
        if final:
            T = c["T"]; it["final"] = dict(pre60=fmean(T - .06, T), post60=fmean(T, T + .06), click=click(f48, T))
            it["final"]["lag"], it["final"]["corr"] = lag(flv, S(c).lv, T, c["a"], c["b"] - c["a"])
        cuts.append(it)
    last = clips[-1]
    end = judge_out(S(last), last["b"], end=True) | dict(key=last["key"], x=round(last["b"], 3))
    res = dict(cuts=cuts, end=end, srcs={k: dict(top=round(s.top, 1), floor=round(s.floor, 1), thr=round(s.thr, 1)) for k, s in srcs.items()})
    if final:
        build = last["T"] + last["b"] - last["a"]
        res["final"] = dict(path=str(final), len=round(len(f16) / SR, 3), edl_len=round(build, 3))
    return res


def suggest(clips, res):
    """판정에서 medium 이상인 끝·시작을 고칠 값으로 바꾼 새 클립 목록(원본 초). 같은 순서·같은 키. 렌더 전 고치기용"""
    out = [dict(c) for c in clips]
    for k, it in enumerate(res["cuts"]):
        j = it.get("in", {})
        if SEV[j.get("sev", "ok")] >= 2 and j["fix"] is not None:
            if j["fix"] < clips[k]["b"] - .1: out[k]["a"] = j["fix"]
            else: j["note"] = "클립 전체가 앞말 조각 → 클립을 빼야 함"   # 12-28 본론1 545.2~545.733 '공식'
        if k and SEV[it.get("out", {}).get("sev", "ok")] >= 2 and it["out"]["fix"] is not None: out[k - 1]["b"] = it["out"]["fix"]
    if SEV[res["end"]["sev"]] >= 2 and res["end"]["fix"] is not None: out[-1]["b"] = res["end"]["fix"]
    return out


def asr_check(res, clips, model="small", device="cpu"):
    """선택: 걸린 자리의 [x−2초, x] 와 [x−2초, 고칠 시각] 을 받아써 끝말 비교(faster-whisper, CPU int8). 없으면 ImportError"""
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device=device, compute_type="int8" if device == "cpu" else "float16"); cache = {}

    def say(src, a, b):
        x = cache.setdefault(src, pcm(src))[max(0, round(a * SR)):round(b * SR)]
        x = np.concatenate([np.zeros(SR // 5, np.float32), x, np.zeros(SR // 5, np.float32)])   # 앞뒤 무음: 끝말을 억지로 잇지 않게
        segs, _ = m.transcribe(x, language="ko", word_timestamps=True, vad_filter=False, beam_size=5, condition_on_previous_text=False)
        return [(w.word.strip(), round(w.probability, 2)) for s in segs for w in s.words]
    for k, it in enumerate(res["cuts"]):
        o = it.get("out")
        if o and SEV[o["sev"]] >= 2 and o["fix"]:
            p = clips[k - 1]; o["asr_used"] = say(p["src"], p["b"] - 2, p["b"])[-3:]; o["asr_fixed"] = say(p["src"], p["b"] - 2, o["fix"])[-3:]
        i = it.get("in")
        if i and SEV[i["sev"]] >= 2 and i["fix"]:
            c = clips[k]; i["asr_used"] = say(c["src"], c["a"], c["a"] + 2)[:3]; i["asr_fixed"] = say(c["src"], i["fix"], c["a"] + 2)[:3]
    return res


def mmss(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def report(res):
    L = []
    for it in res["cuts"]:
        for side in ("out", "in"):
            j = it.get(side)
            if not j or j["sev"] in ("ok",): continue
            at = f"{it['out_key']}@{it['out_x']}" if side == "out" else f"{it['in_key']}@{it['in_y']}"
            num = f"lx{j['lx']} cut{j['cut']} chop{j['chop']} tail{j['tail']}" if side == "out" else f"ly{j['ly']} frag{j['frag']} lost{j['lost']}" + (f" {j['note']}" if j.get("note") else "")
            L.append(f"{mmss(it['T'])}  {it['sec']:6s} {'나감' if side == 'out' else '들어옴'}{j['mode']:1s} {j['sev']:6s} {at}  → {j['fix']}  ({num})")
        h = it.get("head")
        if h and h["sev"] != "ok":
            L.append(f"{mmss(it['T'])}  {it['sec']:6s} 머리{h['mode']:1s} {h['sev']:6s} {it['in_key']}@{it['in_y']}  → {h['fix']}  ("
                     + (f"첫 음절 {h['lost']}초 잘림 '{h['word']}'" if h["mode"] == "M" else f"꼬리 {h['blob']}초 + 쉼 {h['pause']}초 '{h['word'] or '?'}'") + ")")
        if "final" in it and it["final"].get("lag") not in (None, 0.0) and abs(it["final"]["lag"]) > .04:
            L.append(f"{mmss(it['T'])}  완성본이 편집 목록과 {it['final']['lag']:+.2f}초 어긋남(corr {it['final']['corr']})")
    e = res["end"]
    if e["sev"] != "ok": L.append(f"끝     나감{e['mode']} {e['sev']:6s} {e['key']}@{e['x']}  → {e['fix']}")
    n = sum(SEV[it["worst"]] >= 2 for it in res["cuts"]) + (SEV[e["sev"]] >= 2)
    L.append(f"이음 {len(res['cuts'])}곳 중 medium 이상 {n}곳" + (f" | 완성본 {res['final']['len']}초 / 목록 {res['final']['edl_len']}초" if "final" in res else ""))
    return "\n".join(L)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="소리 편집점 검사 (원본 파형)")
    ap.add_argument("kind", choices=["jobs", "build", "edl"]); ap.add_argument("path")
    ap.add_argument("--sys", default=os.environ.get("CUTAUDIT_SYS"), help="jobs: 시스템 폴더(기본 job_dir/../..)")
    ap.add_argument("--sections", default=",".join(SECS)); ap.add_argument("--src-map"); ap.add_argument("--src-dir")
    ap.add_argument("--final", help="완성 mp4 (렌더 후 검사)"); ap.add_argument("--json", help="결과 JSON 저장")
    ap.add_argument("--asr", action="store_true", help="걸린 자리 받아쓰기 비교 (CPU faster-whisper small)")
    a = ap.parse_args(argv)
    secs = a.sections.split(",")
    clips = from_jobs(a.path, a.sys, secs) if a.kind == "jobs" else from_build(a.path, secs, a.src_map, a.src_dir) if a.kind == "build" else from_edl(a.path)
    if not clips: sys.exit("클립이 없음")
    r = audit(clips, a.final)
    if a.asr: asr_check(r, clips)
    r["suggest"] = [dict(sec=c["sec"], key=c["key"], a=c["a"], b=round(c["b"], 3)) for c in suggest(clips, r)]
    if a.json: pathlib.Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(report(r))
    return r


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
