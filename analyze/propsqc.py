"""propsqc — 렌더 전에 편집 props 만으로(＋원본 소스 프레임) 글자 가림·잘림·배지 붙음 후보를 찾는다.

overlapqc(완성 mp4 를 보는 검사)의 '렌더 전' 짝. 편집 프로그램(시스템/editor, Remotion)의 배치 식을 파이썬으로 옮겨
카드(shout)·글줄(lines)·자막(subs)·로고 상자를 시각별로 계산하고, 글자 폭은 실제 글꼴 파일의 advance(fontTools)로 잰다.
글꼴은 편집기와 같게 고른다(Lines key·cine=Batang, photo·paper=NanumPen, 이모지=Segoe UI Emoji 1.37em, 글꼴에 없는 글자=맑은 고딕 Bold),
굵은 면이 없는 시스템 글꼴(Batang)의 fontWeight≥600 은 가짜 굵게 폭(BOLD_EM)을 더하고, 글줄 잘림은 마지막 글자 잉크 끝으로 본다(2026-12-29 실측).
장표 본문은 props 에 없으므로(원본 강의 녹화 속 장표) 원본 소스 프레임에서 글자 마스크를 만들어 창(win/crops) 식대로 화면에 옮긴다.

입력: 작업 폴더 <jobs>/<날짜>  (build/{hook,intro,body,outro}/props.json, concat.txt 순서) — 읽기만.
      원본 소스: <작업폴더>/../../catalog.json 의 path, 기준 폴더 <시스템>/../원본 (sources.py 와 같은 규칙).
출력: <work>/<날짜>/propsqc.json  candidates[{type, part, t0, t1(최종 영상 초), n, detail}], settings
      work = 환경변수 PROPSQC_WORK > VLAB_WORK > lab/../lab-work

찾는 것 (type):
  card_text   카드(shout)·오해 카드(myth, detail.what = myth)가 그 시각 원본 장표 글자를 덮음. 덮인 글자 픽셀 수 ≥ --min-px, 덮인 곳이 그래픽(카메라 아님)
  card_small  card_text 문턱에는 못 미치지만 작은 글자(글줄 높이 10~15, 1080 기준 20~30px: 단계 설명·표 행·사진 캡션)까지 세면 넘음.
              긴 한 줄(폭 > 높이×20 = 장표 맨 아래 출처·각주)은 뺌. 여행 5편 20개 중 맞음 15·애매 5, 강의 녹화 화면 10개는 맞음 0(2026-12-29)
  sub_text    자막 상자가 장표 글자를 덮음 (참고용, 기본 집계 제외)
  logo        자막·카드 글자 상자가 로고 상자와 겹침 (12-24: 로고가 자막 첫 글자를 덮음)
  overflow    글줄(lines) 글자가 줄 폭(overflow:hidden)을 넘어 잘림, 카드·자막이 화면 밖으로 나감 (12-26 '5분'→'5ᄇ')
  crop_clip   확대 창(crops) 가장자리가 원본 장표 글줄을 가로질러 자름 (12-23 15:19, 12-24 13:43 시연 제목)
  badge       창에 보이는 원본 장표에서 번호 배지가 제목 첫 글자에 붙음 (overlapqc.badges 재사용)

사용:
  python analyze/propsqc.py <jobs>/<날짜> [--parts body] [--min-px 150] [--step 1.0]
  환경변수 PROPSQC_FONTS = 글꼴 폴더 목록(os.pathsep). 기본: 사용자/Windows 글꼴 폴더, ~/.claude/skills/shopping-shorts/assets/fonts

설정 근거: 편집기 코드(Wings.tsx·Looks.tsx·themes.tsx, 2026-12-23 기준, 12-29 에 12-25 판의 k7~k11·pass/card/pin/photo/key 추가)의 상수를 그대로 옮김. 편집기 배치가 바뀌면 LAYOUT 부분을 다시 맞춰야 한다.
적용 조건: win(창) + crops 구조의 AI윙스랩 props (12-23~27 다섯 편 모두 해당). scene(생성 장면)·broll 이 덮는 동안은 원본 장표 검사를 건너뛴다.
한계: 생성 장면(scene) 안 글자 배치는 계산하지 않는다. 애니메이션 중간(spring·이동)은 끝 상태로 본다
      (12-27-19: pin 카드가 0.5초 동안 260px 위에서 떨어지며 지나가는 가림 3곳은 못 잡음). typed·numswap·countlist·ribbon 겹침은 안 봄.
      커닝은 빼고 셈(실제보다 약간 넓음). 대체 글꼴(맑은 고딕)은 렌더로 확인 못 한 추정. 글자 마스크는 대비 기준이라 사진 경계도 섞인다.
판정 문턱(2026-12-23 실측): card_text 는 글줄 높이 16~120(960 기준) 글자만 셈(text_lines) — 녹화 화면 작은 글자·상자 테두리 제외.
      logo 는 겹친 넓이 ≥ LOGO_PX(300). crop_clip 은 글줄 높이 ≥16, 2샘플(2초) 이상 이어질 때만.
검증: 12-23~27 다섯 편, 검수 high 13/13, 추가 정답 21/22 (lab/research/findings/2026-12-23_overlapqc.md 2차 절).
속도: 편당 1~4분(CPU, 원본 1초 간격 디코드). 메모리: ffmpeg 묶음당 약 190MB.
테스트: python tests/test_propsqc.py (합성 props + 합성 소스 프레임 정답)
"""
import argparse, json, math, os, re, subprocess, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import overlapqc as oq  # noqa: E402

LAB = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("PROPSQC_WORK") or os.environ.get("VLAB_WORK") or (LAB.parent / "lab-work"))
W, H = 960, 540          # 검사 해상도(화면 1920x1080 의 절반)
PARTS = ("hook", "intro", "body", "outro")
# 로고와 글자 상자가 겹친 넓이(960 좌표 픽셀). 12-24 실제 가림 407~595, 12-23 회전 카드 모서리·12-26 글자 외곽선 띠 12~191 (2026-12-23 실측)
LOGO_PX = 300
# card_small: 작은 글줄 높이(960 기준) 하한·상한(text_lines 하한)과 각주 줄 거르기(폭/높이). 2026-12-29 여행 4편 실측:
# 사람 검수가 짚은 단계 설명·표 행 9~14, 장표 맨 아래 출처 줄 폭/높이 21~48, 내용 글줄 4~18
SMALL_H, SMALL_RATIO = 10, 20

# ---------- 글꼴 ----------
# 편집기(Wings.tsx useFonts·Looks.tsx)가 쓰는 글꼴 전부. 값 = 파일 또는 (파일, ttc 번호).
# SERIF = 'Batang, serif' → Windows batang.ttc 0번(Batang). EMOJI = Chrome(Windows) 이모지 글꼴. FB = 글꼴에 없는 글자의 대체(추정: 맑은 고딕 Bold)
FONT_FILES = {"P900": "Pretendard-Black.otf", "P800": "Pretendard-ExtraBold.otf", "P700": "Pretendard-Bold.otf",
              "BH": "BlackHanSans-Regular.ttf", "DH": "DoHyeon-Regular.ttf", "PEN": "NanumPenScript-Regular.ttf", "SERIF": ("batang.ttc", 0),
              "EMOJI": "seguiemj.ttf", "FB": "malgunbd.ttf"}
# 굵은 면이 없는 시스템 글꼴(Batang)에 fontWeight≥600 을 주면 Chrome(DirectWrite 굵게 흉내)이 글자마다 폭을 늘린다.
# 2026-12-29 실측: Batang 700, 90~92px 렌더 프레임 4줄 23글자 회귀 → 글자당 +0.0131em(잔차 0.6px). 이모지·이모지 뒤 공백은 늘지 않음.
# 웹 글꼴(FontFace 로 올린 NanumPen·DoHyeon·BlackHan)은 가짜 굵게여도 폭이 그대로(12-28-19 NanumPen 700 글줄 4줄 실측 오차 0~2px).
BOLD_EM = 0.0131
BOLD_ADV = {"SERIF"}


def _font_dirs():
    env = os.environ.get("PROPSQC_FONTS")
    if env:
        return [Path(p) for p in env.split(os.pathsep)]
    ds = []
    if os.environ.get("LOCALAPPDATA"):
        ds.append(Path(os.environ["LOCALAPPDATA"]) / "Microsoft/Windows/Fonts")
    if os.environ.get("WINDIR"):
        ds.append(Path(os.environ["WINDIR"]) / "Fonts")
    return ds + [Path.home() / ".claude/skills/shopping-shorts/assets/fonts"]


_fc, _mc = {}, {}


def _font_path(key):
    v = FONT_FILES[key]
    name, idx = v if isinstance(v, tuple) else (v, 0)
    p = next((d / name for d in _font_dirs() if (d / name).exists()), None)
    if p is None:
        raise FileNotFoundError(f"글꼴 {name} 없음 — PROPSQC_FONTS 로 폴더 지정")
    return p, idx


def font(key, size):
    k = (key, int(size))
    if k not in _fc:
        p, idx = _font_path(key)
        _fc[k] = ImageFont.truetype(str(p), int(size), index=idx)
    return _fc[k]


def metrics(key):
    """글꼴 파일의 (cmap, 글자→advance em). fontTools hmtx 그대로(힌팅 반올림 없음 = 브라우저 소수 배치와 같음)."""
    if key not in _mc:
        from fontTools.ttLib import TTFont
        p, idx = _font_path(key)
        t = TTFont(str(p), fontNumber=idx, lazy=True)
        cm, hm, up = t.getBestCmap(), t["hmtx"].metrics, t["head"].unitsPerEm
        _mc[key] = (cm, lambda c: hm[cm[ord(c)]][0] / up)
    return _mc[key]


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2190-\u21FF\u2300-\u23FF]")
MOD = re.compile("[\ufe0e\U0001F3FB-\U0001F3FF]|\u200d.")  # 피부색·글자형 선택자·ZWJ 뒤 글자는 앞 이모지와 한 글리프


def runs(s, key):
    """글자마다 (글자, 쓰는 글꼴). Chrome 처럼: 1F000 이상 또는 FE0F 가 붙은 기호 → 이모지 글꼴, 글꼴에 없는 글자 → 대체 글꼴.
    shortcut: ZWJ 이모지는 한 글리프로 봄(Segoe UI Emoji 가 그 조합을 지원한다고 가정), 아니면 브라우저는 여러 개로 그린다."""
    s = MOD.sub("", s or "")
    out = []
    cm = metrics(key)[0]
    for i, c in enumerate(s):
        if c == "\ufe0f":
            continue
        vs = i + 1 < len(s) and s[i + 1] == "\ufe0f"
        if ord(c) >= 0x1F000 or (vs and EMOJI.match(c)) or (EMOJI.match(c) and ord(c) not in cm and ord(c) not in metrics("FB")[0]):
            out.append((c, "EMOJI" if ord(c) in metrics("EMOJI")[0] else "FB"))
        else:
            out.append((c, key if ord(c) in cm else "FB"))
    return out


def text_w(s, key, size, ls=0.0, bold=False):
    """브라우저 글자 폭: 글자마다 실제 글꼴 advance(없는 글자는 대체 글꼴, 이모지는 Segoe UI Emoji 1.37em) + letterSpacing×글자수
    + 가짜 굵게(bold, Batang 만) BOLD_EM×이모지 아닌 글자수. 커닝은 빼고 셈(넓게 = 넘침 쪽으로 안전)."""
    rs = runs(s, key)
    w = sum(metrics(f)[1](c) if ord(c) in metrics(f)[0] else 1.0 for c, f in rs) * size
    if bold and key in BOLD_ADV:
        w += BOLD_EM * size * max(0, sum(f != "EMOJI" for _, f in rs) - (1 if rs and rs[0][1] == "EMOJI" else 0))
    return w + ls * len(rs)


def ink_w(s, key, size, ls=0.0, bold=False):
    """overflow:hidden 에서 보이는 끝 = 마지막 글자의 잉크 오른끝. advance 끝보다 오른쪽 여백(Batang 92px '크' 5px)만큼 짧다."""
    w = text_w(s, key, size, ls, bold)
    rs = runs(s.rstrip(), key)
    if not rs or rs[-1][1] == "EMOJI":
        return w - ls
    c, f = rs[-1]
    bb = font(f, size).getmask(c).getbbox()
    adv = metrics(f)[1](c) * size if ord(c) in metrics(f)[0] else size
    return w - ls - (max(0.0, adv - bb[2]) if bb else 0.0)


def _lh_em(key):
    """CSS line-height: normal (Chrome·DirectWrite): USE_TYPO_METRICS 면 typo 높이+typoLineGap, 아니면 max(win 높이, hhea 높이+lineGap).
    2026-12-29 확인: Batang 100px + 이모지 줄의 key 외침 상자 높이 실측 185 = 131(Segoe UI Emoji win 1.33em, hhea lineGap 은 안 더함) + 여백·테두리 54."""
    k = ("lh", key)
    if k not in _mc:
        from fontTools.ttLib import TTFont
        p, idx = _font_path(key)
        t = TTFont(str(p), fontNumber=idx, lazy=True)
        o, h, up = t["OS/2"], t["hhea"], t["head"].unitsPerEm
        _mc[k] = ((o.sTypoAscender - o.sTypoDescender + o.sTypoLineGap) if o.fsSelection & 128 else max(o.usWinAscent + o.usWinDescent, h.ascent - h.descent + h.lineGap)) / up
    return _mc[k]


def line_h(key, size, lh=None, s=""):
    """한 줄 높이. 줄에 대체 글꼴(이모지 등)이 섞이면 그 글꼴의 줄 높이까지 커진다."""
    if lh:
        return size * lh
    return size * max(_lh_em(f) for f in {key} | {f for _, f in runs(s, key)})


def em_looks(s):
    """Looks.tsx em(): 편집기가 글자 크기를 정할 때 쓰는 추정 폭."""
    return sum(0.95 if re.match("[가-힣]", c) else 0.28 if c == " " else 0.7 if re.match("[A-Z%]", c) else 0.58 for c in s)


def fit(s, base, w):
    return min(base, math.floor(w / max(0.5, em_looks(s))))


# ---------- 배치 (편집기 식 그대로, 1920x1080 좌표) ----------
def rect(cx, bottom, w, h, rot=0.0, left=None, skip=0.0):
    """가운데 cx(또는 left) · 화면 아래에서 bottom 위 · 회전(도) → 꼭짓점 4개. skip = 왼쪽에서 뺄 폭(아이콘), 회전 중심은 그대로"""
    x0 = left if left is not None else cx - w / 2
    y1 = 1080 - bottom
    c = np.array([x0 + w / 2, y1 - h / 2])
    pts = np.array([[x0 + skip, y1 - h], [x0 + w, y1 - h], [x0 + w, y1], [x0 + skip, y1]], float)
    if rot:
        a = math.radians(rot)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        pts = (pts - c) @ R.T + c
    return pts


def cut(s, hi):
    """Looks.tsx cut(): 글을 강조(hi) 조각과 나머지로 자름 → [(조각, 강조?)]"""
    out, r = [], s
    while r:
        hits = [(r.find(x), x) for x in (hi or []) if x and r.find(x) >= 0]
        if not hits:
            out.append((r, False)); break
        b, w = min(hits, key=lambda h: h[0])
        if b:
            out.append((r[:b], False))
        out.append((w, True)); r = r[b + len(w):]
    return out


def shout_box(e):
    """Looks.tsx Shout. 반환 (상자 꼭짓점, 글자(아이콘 뺀) 상자 꼭짓점, 글자 폭)"""
    k, icon = e.get("k"), (e.get("icon", "") + " " if e.get("icon") else " ")
    txt = icon + e["text"]
    S = lambda b: fit(e["text"] + ("  " if e.get("icon") else ""), b, 1500)
    bot = e.get("bottom", 90)
    if k == "chat":
        fs = S(104); tw = text_w(txt, "P900", fs, -4); th = line_h("P900", fs, s=txt)
        return rect(960, bot, tw + 120, th + 50), rect(960, bot + 30, tw, th, skip=text_w(icon, "P900", fs, -4)), tw
    if k == "night":
        fs = S(124); tw = text_w(txt, "BH", fs, 2); th = line_h("BH", fs, s=txt)
        return rect(960, bot - 8, tw + 16, th + 16), rect(960, bot - 8, tw + 16, th + 16, skip=8 + text_w(icon, "BH", fs, 2)), tw
    if k == "paper":
        fs = S(112); tw = text_w(txt, "BH", fs); th = line_h("BH", fs, s=txt)
        return rect(960, bot, tw + 116, th + 56, -4), rect(960, bot + 34, tw, th, -4, skip=text_w(icon, "BH", fs)), tw
    if k == "pass":  # 아이콘 칸(0.8em 이모지 + 좌우 34 + 점선 6) | 글 칸 BH, 여백 44/56
        fs = S(100); iw = text_w(e.get("icon") or "✈", "BH", fs * 0.8) + 74; tw = text_w(e["text"], "BH", fs, -2); th = line_h("BH", fs, s=e["text"])
        return rect(960, bot, iw + tw + 100, th + 38, -1.6), rect(960, bot + 24, iw + tw + 100, th, -1.6, skip=iw + 44), tw
    if k == "card":  # 테두리 8, 여백 60/40, 글 BH, 사이 34, 우표 칸 120x140
        fs = S(104); tw = text_w(e["text"], "BH", fs, -2); th = line_h("BH", fs, s=e["text"]); bw = 16 + 60 + tw + 34 + 120 + 40
        return rect(960, bot, bw, max(th, 140) + 60), rect(960, bot + 34, bw, th, skip=68), tw
    if k == "pin":  # 여백 30/60, 핀 110, 글 BH. inline-flex(gap 26) 안에 강조 조각(cut)이 각각 flex 항목이라 조각마다 gap 이 붙고 조각 끝 공백은 사라진다
        fs = S(104); seg = [x.strip() for x, _ in cut(e["text"], e.get("hi"))]  # 2026-12-29 12-27-19 '거예요' → 화면 '거 예요'
        tw = sum(text_w(x, "BH", fs, -2) for x in seg) + 26 * (len(seg) - 1); th = line_h("BH", fs, s=e["text"]); bw = 30 + 110 + 26 + tw + 60
        return rect(960, bot, bw, max(th, 110) + 38), rect(960, bot + 24, bw, th, skip=166), tw
    if k == "photo":  # 여백 54, 위 띠 26, 글 NanumPen 900(가짜 굵게)
        fs = S(128); tw = text_w(txt, "PEN", fs, -1, True); th = line_h("PEN", fs, s=txt)
        return rect(960, bot, tw + 108, th + 76, -3), rect(960, bot + 30, tw, th, -3, skip=text_w(icon, "PEN", fs, -1)), tw
    if k == "key":  # 테두리 4, 여백 64, 글 Batang 700(가짜 굵게)
        fs = S(100); tw = text_w(txt, "SERIF", fs, -2, True); th = line_h("SERIF", fs, s=txt)
        return rect(960, bot, tw + 136, th + 54), rect(960, bot + 32, tw, th, skip=text_w(icon, "SERIF", fs, -2)), tw
    if k == "cine":
        fs = S(108); tw = text_w(e["text"], "SERIF", fs, -5 + 10 * 0.5, True); th = line_h("SERIF", fs, s=e["text"])
        bot = e.get("bottom", -16)
        return rect(960, bot, 1920 * 0.7, 210), rect(960, bot + (210 - th) / 2, tw, th), tw
    if k == "news":
        fs = S(112); tw = text_w(e["text"], "BH", fs); th = line_h("BH", fs, s=e["text"])
        b = rect(0, e.get("bottom", 84), 70 + tw + 114, th + 40, left=0)
        return b, rect(0, e.get("bottom", 84) + 26, tw, th, left=114), tw
    fs = S(112); tw = text_w(txt, "BH", fs); th = line_h("BH", fs, s=txt)        # comic(기본)
    return rect(960, bot, tw + 124, th + 58, -2.5), rect(960, bot + 36, tw, th, -2.5, skip=text_w(icon, "BH", fs)), tw


def em_fit(s):
    """fit.ts em(): Myth.tsx 가 글자 크기를 정할 때 쓰는 추정 폭"""
    return sum(0.36 if re.match(r"[ .,·:'!|()\-]", c) else 0.66 if re.match("[0-9a-z]", c) else 0.78 if re.match(r"[A-Z$%+~]", c) else 0.94 for c in s)


def myth_rects(e, t):
    """Myth.tsx(오해 카드): 오른쪽(side=left 면 왼쪽) 80, 위 top(170)에서 세로로 쌓인 칩. 끝 상태로 봄.
    정답(answer) 전: 라벨 칩(P800 34px) + 그때까지 말한 오해 칩(P900, 크기 min(60, 760/em)) / 정답 뒤 0.2초부터: 정답 칩 하나(테두리 5)."""
    right, out, a = e.get("side") != "left", [], e.get("answer")
    y = e.get("top", 170)
    put = lambda w, h: out.append(rect(0, 1080 - y - h, w, h, left=(1840 - w) if right else 80))
    if a and t >= a["t"] + 0.2:
        lead = a.get("lead", "핵심은"); sz = min(76, math.floor(800 / max(0.5, em_fit(lead) + 0.5 + em_fit(a["text"]))))
        w = (text_w(lead, "P800", sz * 0.72, -1.5) + sz * 0.3 if lead else 0) + text_w(a["text"], "P900", sz, -1.5) + 72 + 10
        put(w, line_h("P900", sz) + 38 + 10)
        return out
    h = line_h("P800", 34) + 14; put(text_w(e.get("label", "흔한 오해"), "P800", 34, -0.5) + 40, h); y += h + 18
    for it in e.get("items", []):
        if t < it["t"]:
            break
        sz = min(60, math.floor(760 / max(0.5, em_fit(it["text"]))))
        h = line_h("P900", sz) + 32; put(text_w(it["text"], "P900", sz, -1.5) + 60, h); y += h + 18
    return out


LINES_FONT = {"paper": "PEN", "cine": "SERIF", "photo": "PEN", "key": "SERIF"}  # Looks.tsx Lines S[k].f, 나머지(night·news·comic·pass·card·pin) BH

SUB_LOOK = {  # LookSub: (글꼴, 기본 크기, 자간, 줄높이, 가로 여백 합(테두리·띠 포함), 세로 여백 합, bottom(body, hook, 그외), 가짜 굵게)
    "bubble": ("P800", 56, -2, None, 88, 34, (62, 70, 70), False),
    "under": ("DH", 70, -1, None, 0, 10, (34, 76, 76), False),
    "paper": ("PEN", 88, -1, 1.05, 92, 24, (34, 70, 70), True),
    "cine": ("SERIF", 62, -2, None, 68, 16, (50, 46, 52), True),
    "lower": ("P800", 58, -2, None, 94, 26, (84, 84, 84), False),
    "comic": ("BH", 76, 0, None, 16, 16, (30, 64, 64), False),
    "pass": ("P800", 58, -2, None, 96, 22, (26, 64, 64), False),
    "card": ("P800", 58, -2, None, 108, 22, (26, 64, 64), False),
    "pin": ("P800", 58, -2, None, 92, 22, (30, 64, 64), False),
    "photo": ("P900", 60, -2, None, 0, 0, (30, 64, 64), False),
    "key": ("P700", 56, -1.5, None, 88, 28, (28, 64, 64), False),
}
THEME_SUB = {"k1": "bubble", "k2": "under", "k3": "paper", "k4": "cine", "k5": "lower", "k6": "comic",
             "k7": "pass", "k8": "card", "k9": "pin", "k10": "photo", "k11": "key"}  # themes.tsx sub (2026-12-25 기준)


def sub_box(s, theme, section):
    """자막 글자 상자(1920 좌표). themes.tsx: k* 는 LookSub, 그 외(t9 등)는 OldSubs karaoke 로 봄."""
    look = THEME_SUB.get(theme)
    if look:
        fk, base, ls, lh, px, py, bots, bold = SUB_LOOK[look]
        z = 1.22 if section == "hook" else 0.95 if section == "body" else 1.05
        fs = base * z
        bot = bots[0] if section == "body" else bots[1] if section == "hook" else bots[2]
        # shortcut: 강조(hi) 글자가 fontWeight 900 으로 조금 더 넓은 것은 안 셈, 강조가 길어 넘침이 아슬아슬하면 P900 로 다시 재기
        tw = text_w(s["text"], fk, fs, ls, bold); th = line_h(fk, fs, lh, s["text"])
        if look == "lower":
            return rect(0, bot, tw + px + 20, th + py, left=70), tw
        return rect(960, bot, tw + px, th + py), tw
    big = 1.25 if section == "hook" else 0.88 if section == "body" else 1.0
    fs = 64 * big; tw = text_w(s["text"], "P900", fs, -1.2); th = line_h("P900", fs, s=s["text"])
    return rect(960, 50 if section == "body" else 78, tw + 12, th + 12), tw


def logo_box(p):
    """Wings.tsx Logo: left 34, top 28(+logoY), 안쪽 여백 8/22/8/12, 엠블럼 높이 52(400x267), 글자 Pretendard 900 34px"""
    tw = text_w("AI윙스랩", "P900", 34, -0.5)
    w = 2 + 12 + 52 * 400 / 267 + 12 + tw + 22 + 2
    y0 = 28 + (p.get("logoY") or 0)
    return np.array([[34, y0], [34 + w, y0], [34 + w, y0 + 72], [34, y0 + 72]], float)


def lines_rows(e, t):
    """Looks.tsx Lines: 보이는 줄마다 (줄 상자, 필요한 폭, 줄 폭) — 필요한 폭 > 줄 폭 이면 overflow:hidden 으로 잘림"""
    w = e.get("w", 860)
    n = len(e["items"])
    big = e.get("size", 92 if n > 3 else 116)
    fk = LINES_FONT.get(e.get("k"), "BH")
    out = []
    for m in e["items"]:
        if t < m["t"]:
            continue
        fs = fit(("가 " if m.get("icon") else "") + m["text"], big, w - 20)
        # Looks.tsx Lines: fontWeight = BH 면 400, 아니면 700(굵은 면 없음 → 가짜 굵게, 폭이 느는 것은 Batang 만). 줄 상자는 padding 없음(폭 w, overflow:hidden)
        need = ink_w((m["icon"] + " " if m.get("icon") else "") + m["text"], fk, fs, bold=fk != "BH")
        out.append((m, fs, need, w))
    return out


# ---------- 창·원본 ----------
# Looks.tsx frameCss 의 border 두께(×g). box-sizing 기본(content-box)이라 창 안 영상은 테두리 두께만큼 오른쪽·아래에서 시작한다.
# 2026-12-29 확인: 12-25-19(window 16px) 장표 글줄이 이전 계산보다 16px 아래(완성본 프레임 실측 682 ↔ 계산 664).
FRAME_BORDER = {"phone": 16, "polaroid": 22, "comic": 12, "window": 16, "stamp": 18, "map": 10, "gold": 3}


def ease_io(x):  # cubic-bezier(0.65,0,0.35,1) 근사
    x = min(1.0, max(0.0, x))
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def win_at(p, t):
    """Wings.tsx winAt + WinLayer: 화면 창 사각형(1920 좌표)과 원본에서 보이는 사각형"""
    c = {"x": 0.0, "y": 0.0, "w": 1920.0, "full": 0.0}
    for k in p.get("crops", []):
        if t < k["t"]:
            break
        q = ease_io((t - k["t"]) / k["d"]) if k.get("d", 0) > 0 else 1
        for n, dv in (("x", 0), ("y", 0), ("w", 1920), ("full", 0)):
            c[n] += (k.get(n, dv) - c[n]) * q
    win = p["win"]
    g = 1 - c["full"]
    w = 1920 + (win["w"] - 1920) * g
    ar = 9 / 16 + (win.get("ar", 9 / 16) - 9 / 16) * g
    b = FRAME_BORDER.get(win.get("frame"), 0) * g  # 창 테두리(content-box 밖)만큼 영상이 오른쪽·아래로 밀림
    scr = (win["x"] * g + b, win["y"] * g + b, w, w * ar)
    k = w / c["w"]
    src = (c["x"], c["y"], c["w"], w * ar / k)
    return scr, src, k


def covered(p, t):
    """원본이 안 보이는 시각: 생성 장면(scene)·보조 화면(broll)"""
    return any(e["type"] in ("scene", "broll") and e["t0"] <= t < e["t1"] for e in p["events"])


def clip_at(p, t):
    for c in p["clips"]:
        if c["start"] <= t < c["start"] + c["dur"]:
            return c, c["srcStart"] + t - c["start"]
    return None, None


def source_path(job, key):
    sysd = job.parent.parent
    cat = json.loads((sysd / "catalog.json").read_text(encoding="utf-8"))
    ent = next((e for e in cat if e.get("key") == key), None)
    return (sysd.parent / "원본" / ent["path"]) if ent else None


def grab_many(video, times):
    """원본 소스에서 여러 시각을 960x540 으로. 30초 안 시각끼리 한 번의 ffmpeg(4fps)로 읽는다(메모리 약 190MB)."""
    out = {}
    times = sorted(times)
    i = 0
    while i < len(times):
        j = i
        while j + 1 < len(times) and times[j + 1] - times[i] < 30:
            j += 1
        t0, t1 = times[i], times[j]
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, t0 - 0.05):.3f}", "-i", str(video), "-t", f"{t1 - t0 + 0.3:.3f}",
               "-vf", f"fps=4,scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
        r = subprocess.run(cmd, capture_output=True)
        buf = np.frombuffer(r.stdout, np.uint8)
        n = len(buf) // (W * H * 3)
        fr = buf[: n * W * H * 3].reshape(n, H, W, 3) if n else None
        for t in times[i:j + 1]:
            if fr is not None:
                out[t] = fr[min(n - 1, int(round((t - t0) * 4)))]
        i = j + 1
    return out


def text_mask(bgr):
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return np.abs(g.astype(np.int16) - cv2.medianBlur(g, 31).astype(np.int16)) > 40


def text_lines(sT, hmin=16, hmax=120):
    """화면(960) 글자 마스크에서 글줄 높이 hmin~hmax 인 것만. 녹화 화면 작은 UI 글자(높이 1~15)와
    상자 테두리(330 이상)를 뺀다. 2026-12-23 실측: 검수 high 글줄 18~95, 녹화 화면 1~17, 상자 테두리 337~361."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(sT.astype(np.uint8), np.ones((1, 9), np.uint8)), 8)
    ok = np.zeros(n, bool)
    ok[1:] = (st[1:, 3] >= hmin) & (st[1:, 3] <= hmax)
    return ok[lab] & (sT > 0)


def small_text(sT, hmin=SMALL_H, hmax=16, ratio=SMALL_RATIO):
    """text_lines 가 뺀 작은 글줄(높이 hmin~hmax-1) 중 폭 ≤ 높이×ratio 인 것. 긴 한 줄(장표 맨 아래 출처·각주)은 뺀다."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(sT.astype(np.uint8), np.ones((1, 9), np.uint8)), 8)
    ok = np.zeros(n, bool)
    ok[1:] = (st[1:, 3] >= hmin) & (st[1:, 3] < hmax) & (st[1:, 2] <= ratio * st[1:, 3])
    return ok[lab] & (sT > 0)


def to_screen(img, scr, src, k, interp=cv2.INTER_LINEAR):
    """원본(960 좌표) → 화면(960 좌표). 창 밖은 0, valid 마스크 같이"""
    sx, sy, sw, sh = [v / 2 for v in scr]
    M = np.float32([[k, 0, sx - src[0] / 2 * k], [0, k, sy - src[1] / 2 * k]])
    out = cv2.warpAffine(img, M, (W, H), flags=interp, borderValue=0)
    valid = np.zeros((H, W), bool)
    valid[max(0, int(sy)):int(sy + sh), max(0, int(sx)):int(sx + sw)] = True
    if out.ndim == 3:
        out[~valid] = 0
    else:
        out = out & valid
    return out, valid


def poly_mask(pts):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(pts / 2).astype(np.int32)], 1)
    return m > 0


def panel_edge_near(img, X, side, y0, y1, reach=40):
    """확대 창 가장자리 X 바로 바깥(reach px 안)에 원본 패널의 곧은 세로 테두리가 있는가.
    있으면 편집기가 시연 창(패널) 안쪽만 보이게 일부러 자른 것(lay.py X.Z) — 의도한 크롭으로 본다."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.int16)
    a, b = max(0, int(y0)), min(H, int(y1))
    if b - a < 40:
        return False
    cols = range(max(1, int(X) - reach), int(X) + 3) if side == "left" else range(int(X) - 3, min(W - 1, int(X) + reach))
    for c in cols:
        if (np.abs(g[a:b, c + 1] - g[a:b, c - 1]) > 25).mean() >= 0.6:
            return True
    return False


def crop_clips(T, src, img=None):
    """원본 글자 마스크 T(960) 에서 보이는 사각형 src 의 왼/오른쪽 가장자리가 글줄을 가로지르는가.
    img 를 주면 가장자리 바깥에 패널 테두리가 있는 것(의도한 시연 창 크롭)에 panel=True 를 붙인다."""
    x0, y0, w, h = [v / 2 for v in src]
    x1, y1 = x0 + w, y0 + h
    out = []
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(T.astype(np.uint8), np.ones((3, 15), np.uint8)), 8)
    for i in range(1, n):
        bx, by, bw, bh, _a = st[i]
        # 높이 16 미만(원본 1080 기준 32px)은 장표 구석 작은 머리말 — 확대하면 늘 잘리고 검수에서 문제 삼지 않음(12-23·27 실측 오탐 20여 개)
        if not (16 <= bh <= 90 and bw >= bh) or by + bh < y0 or by > y1:  # 단어 단위 덩어리(2글자 폭≈2h)도 포함
            continue
        for side, X in (("left", x0), ("right", x1)):
            if not (bx + 8 < X < bx + bw - 8) or X <= 2 or X >= W - 2:   # 원본 화면 끝과 같은 가장자리는 잘림 아님
                continue
            comp = (lab[by:by + bh, bx:bx + bw] == i) & T[by:by + bh, bx:bx + bw]
            xs = np.arange(bx, bx + bw)
            inside = comp[:, (xs >= x0) & (xs < x1)].sum()
            outside = comp[:, (xs < x0) | (xs >= x1)].sum()
            if inside >= 60 and outside >= 40:
                pn = img is not None and panel_edge_near(img, X, side, y0, y1)
                out.append({"side": side, "y": int(by), "h": int(bh), "in": int(inside), "out": int(outside), "panel": bool(pn)})
    return out


# ---------- 검사 ----------
def offsets(job):
    order = []
    cc = job / "concat.txt"
    if cc.exists():
        order = [re.search(r"render/(\w+)\.mp4", l).group(1) for l in cc.read_text(encoding="utf-8").splitlines() if "render/" in l]
    order = order or list(PARTS)
    off, res = 0.0, []
    for s in order:
        p = json.loads((job / "build" / s / "props.json").read_text(encoding="utf-8"))
        res.append((s, off, p))
        off += p["dur"]
    return res


def HIDE_SUBS(p):
    """자막을 끄는 이벤트 종류(Wings.tsx). p["_keep_subs"] 가 참이면 외침이 떠도 자막 유지(편집기 수정안 비교용)."""
    return ("punch", "qcard") if p.get("_keep_subs") else ("punch", "shout", "qcard")


def frame_hits(p, t, img, step=1.0, min_px=150):
    """part 시각 t 의 원본 프레임 img(960x540)로 crop_clip·badge·card_text·sub_text 판정"""
    hits = []
    theme, section = p.get("theme"), p.get("style")
    quiet = any(e["type"] in HIDE_SUBS(p) and e["t0"] <= t < e["t1"] for e in p["events"])
    shouts = [e for e in p["events"] if e["type"] == "shout"]
    scr, src, k = win_at(p, t)
    T = text_mask(img)
    simg, valid = to_screen(img, scr, src, k)
    sraw, _ = to_screen(T.astype(np.uint8), scr, src, k, cv2.INTER_NEAREST)
    sT = text_lines(sraw)
    small = None
    x0, y0, x1, y1 = int(src[0] / 2), int(src[1] / 2), int((src[0] + src[2]) / 2), int((src[1] + src[3]) / 2)
    gr_vis = oq.graphic_ratio(img[max(0, y0):y1, max(0, x0):x1])  # 장표 0.77~0.95, 카메라 0.43~0.58 (원본 실측)
    if gr_vis >= 0.65:  # 카메라 화면 속 칠판 글씨 등은 뺌
        hits += [(t, t + step, "crop_panel" if c["panel"] else "crop_clip", c) for c in crop_clips(T, src, img)]
    raw = {"t": t, "bd": oq.badges(simg), "ov": None, "cl": []}
    hits += [(t, t + step, "badge", b) for _, _, b in oq.hits_of([raw])]
    for e in shouts + [e for e in p["events"] if e["type"] == "myth"]:
        if not (e["t0"] + 0.3 <= t < e["t1"] - 0.2):
            continue
        m = (np.any([poly_mask(r) for r in myth_rects(e, t)], axis=0) if e["type"] == "myth" else poly_mask(shout_box(e)[0])) & valid
        mt = {"what": "myth"} if e["type"] == "myth" else {}
        px = int((m & sT).sum())
        gr = gr_vis  # 카드 밑 좁은 곳은 큰 글자 테두리 때문에 낮게 나와(12-23 4:50 0.61) 창에 보이는 원본 전체로 판정
        if px >= min_px:
            if gr >= 0.65:
                hits.append((t, t + step, "card_text", {"text": e.get("text") or e["items"][0]["text"], "px": px, "gr": round(gr, 2), **mt}))
        elif gr >= 0.65:
            small = small_text(sraw) if small is None else small
            ps = int((m & small).sum())
            if px + ps >= min_px:
                hits.append((t, t + step, "card_small", {"text": e.get("text") or e["items"][0]["text"], "px": px, "small": ps, "gr": round(gr, 2), **mt}))
    sb = next((x for x in p["subs"] if x["t0"] <= t < x["t1"]), None)
    if sb and not quiet:
        m = poly_mask(sub_box(sb, theme, section)[0]) & valid
        px = int((m & sT).sum())
        if px >= min_px:
            hits.append((t, t + step, "sub_text", {"text": sb["text"], "px": px}))
    return hits


def check_part(job, s, p, step=1.0, min_px=150, src_frames=True):
    hits = []
    theme, section = p.get("theme"), p.get("style", s)
    L = logo_box(p)
    Lm = poly_mask(L)
    quiet = lambda t: any(e["type"] in HIDE_SUBS(p) and e["t0"] <= t < e["t1"] for e in p["events"])
    # 자막: 로고 겹침·화면 밖 (원본 필요 없음)
    for sb in p["subs"]:
        tm = (sb["t0"] + sb["t1"]) / 2
        if quiet(tm):
            continue
        box, tw = sub_box(sb, theme, section)
        a = int((poly_mask(box) & Lm).sum())
        if a >= LOGO_PX:
            hits.append((sb["t0"], sb["t1"], "logo", {"what": "sub", "text": sb["text"], "px": a}))
        if box[:, 0].min() < 0 or box[:, 0].max() > 1920:
            hits.append((sb["t0"], sb["t1"], "overflow", {"what": "sub", "text": sb["text"], "w": round(tw)}))
    shouts = [e for e in p["events"] if e["type"] == "shout"]
    for e in shouts:
        box, tbox, tw = shout_box(e)
        a = int((poly_mask(tbox) & Lm).sum())
        if a >= LOGO_PX:
            hits.append((e["t0"], e["t1"], "logo", {"what": "shout", "text": e["text"], "px": a}))
        xs = np.vstack([box, tbox])[:, 0]  # 상자(padding·테두리 포함)든 글자든 화면 밖이면 넘침
        if xs.min() < 0 or xs.max() > 1920:
            hits.append((e["t0"], e["t1"], "overflow", {"what": "shout", "text": e["text"], "w": round(xs.max() - xs.min())}))
    for e in p["events"]:
        if e["type"] != "lines":
            continue
        for m, fs, need, w in lines_rows(e, e["t1"] - 0.01):
            if need > w:
                hits.append((max(e["t0"], m["t"]), e["t1"], "overflow", {"what": "lines", "text": m["text"], "need": round(need), "w": w, "fs": fs}))
    if not src_frames:
        return hits
    # 원본 장표가 보이는 시각을 step 간격으로
    ts = [round(t, 3) for t in np.arange(0, p["dur"], step) if not covered(p, t)]
    by_src = {}
    for t in ts:
        c, st = clip_at(p, t)
        if c:
            by_src.setdefault(c["src"], []).append((t, st))
    for key, lst in by_src.items():
        v = source_path(job, Path(key).stem)
        if not v or not v.exists():
            continue
        fr = grab_many(v, [st for _, st in lst])
        for t, st in lst:
            img = fr.get(st)
            if img is None:
                continue
            hits += frame_hits(p, t, img, step, min_px)
    return hits


def group(hits, gap=1.5):
    out = []
    for typ in sorted({h[2] for h in hits}):
        hs = sorted([h for h in hits if h[2] == typ], key=lambda h: h[0])
        cur = None
        for a, b, _, d in hs:
            if cur and a - cur["t1"] <= gap and (typ != "overflow" or cur["detail"] == d):  # 넘친 글줄은 줄마다 따로(고칠 문구가 줄마다 다름)
                cur["t1"] = max(cur["t1"], b); cur["n"] += 1
            else:
                cur and out.append(cur)
                cur = {"type": typ, "t0": a, "t1": b, "n": 1, "detail": d}
        cur and out.append(cur)
    return out


def run(job, parts=None, step=1.0, min_px=150, src_frames=True):
    job = Path(job)
    cands = []
    for s, off, p in offsets(job):
        if parts and s not in parts:
            continue
        for c in group(check_part(job, s, p, step, min_px, src_frames)):
            if c["type"] in ("crop_clip", "crop_panel") and c["n"] < 2:  # 확대 이동 중 한 샘플만 걸친 것은 버림
                continue
            c.update(part=s, t0=round(c["t0"] + off, 2), t1=round(c["t1"] + off, 2))
            cands.append(c)
    out = WORK / job.name
    out.mkdir(parents=True, exist_ok=True)
    res = {"job": job.name, "settings": {"step": step, "min_px": min_px}, "count": {}, "candidates": cands}
    for c in cands:
        res["count"][c["type"]] = res["count"].get(c["type"], 0) + 1
    (out / "propsqc.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("job")
    ap.add_argument("--parts", default="")
    ap.add_argument("--step", type=float, default=1.0)
    ap.add_argument("--min-px", type=int, default=150)
    ap.add_argument("--no-src", action="store_true", help="원본 프레임 없이 props 만(로고·넘침)")
    a = ap.parse_args()
    r = run(a.job, [x for x in a.parts.split(",") if x], a.step, a.min_px, not a.no_src)
    print(json.dumps(r["count"], ensure_ascii=False))
