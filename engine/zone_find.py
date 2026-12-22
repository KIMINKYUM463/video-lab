"""화면 녹화 구간에서 확대할 구역 후보를 자동으로 찾는다 → zone_zoom.py 가 받는 zones.json + 근거·확신도 + review 목록.

python engine/zone_find.py 녹화.mp4 --t0 661.9 --t1 827.7 [--words words.json] [--shift 0] [--no-ocr] -o zones.json
  words.json : [{"w": "감귤을", "s": 671.8, "e": 672.1}, ...]  녹화 시각(초). 받아쓰기 단어 (heard.json 형식)
  --shift    : 출력 시각 = 녹화 시각 + shift (props 시각이 녹화와 다를 때)
신호 (구역마다 why 에 적힌다)
  change    : 프레임 차이로 일부만 바뀐 곳 (입력·클릭·새 칸)
  spotlight : 바깥이 어두워지고 한 칸만 밝게 남은 곳 (강의 녹화의 강조 상자)
  click     : 커서가 멈춘 자리 바로 옆에서 화면이 바뀜 / dwell: 커서가 멈춘 자리
  speech    : 말한 단어가 화면 글자(Windows OCR)와 같다 → 그 글자 덩어리, 시각 = 말한 시각
확신도 conf = 1 - Π(1 - 신호 무게). CONF_OK 이상이고 zone_zoom 시간 규칙(앞에 전체 1.5초, 다음 화면 전환까지 이동+머무름 1.5~2초)을
지키고 x1.15 넘게 확대되는 것만 items(구역마다 묶음 하나), 나머지는 이유를 붙여 review.
--area x,y,w,h : 녹화 화면 자리. 강의 영상처럼 녹화 둘레에 제목·단계 표시가 있으면 꼭 준다 (그 글자를 구역으로 잡지 않게).
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path
import math
import numpy as np, cv2
from zone_zoom import HOLD_S, fit

FPS = 5                  # 분석 프레임 (0.2초 간격)
SW, SH = 480, 270        # 차이 계산 해상도 (1920 의 1/4)
K = 1920 / SW
SCENE = 0.30             # 이만큼 넘게 바뀌면 새 화면(또는 강조 상자)
TINY = 0.0015            # 이만큼 안 바뀌면 무시 (커서·깜빡임)
# 무게·문턱: 2026-12-17-07 손 확대 22개로 고르고 2026-12-17-19 손 확대 19개(손대지 않은 표본)로 확인 → 맞는 구역 60% (시각 무작위 23%)
W8 = {"spotlight": .55, "speech": .40, "change": .40, "click": .25, "dwell": .25}
CONF_OK = .4
OVERVIEW_S = 1.6         # zone_zoom 의 1.5초보다 조금 길게
HOLD_MAX = 6.0           # 한 구역을 이보다 오래 확대해 두지 않는다
DELAY_MAX = 0.0          # >0 이면 전환 직후 구역을 이만큼까지 늦춰 들어간다. 0 = 끔: 손 편집도 전환 직후에 확대하고(C·D 41개 중 10개) 깜빡임은 전환 직전 확대만 만든다
JOSA = re.compile(r"(으로|에서|까지|부터|이랑|이에요|예요|해요|에요|이죠|이고|하고|은|는|이|가|을|를|에|의|도|로|랑|과|와|만|요|죠)$")


def decode(video, t0, t1, size, fps=FPS):
    w, h = size
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", str(video), "-t", f"{t1 - t0:.3f}",
                          "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(w * h)) == w * h:
        yield np.frombuffer(b, np.uint8).reshape(h, w)
    p.wait()


def arrow(h):
    """흔한 화살표 커서(흰 몸통·검은 테) 틀, 마스크, 몸통 안쪽·테 자리. 끝점 = (1.5, 1.5)."""
    P = np.round((np.array([[0, 0], [0, 16], [4, 12], [7, 18], [9, 17], [6, 11], [11, 11]], np.float32) * h / 19 + 1.5) * 8).astype(np.int32)
    t = np.full((h + 4, int(12 * h / 19) + 4), 255, np.uint8); fill = np.zeros_like(t); line = np.zeros_like(t)
    th = max(1, round(h / 20))
    cv2.polylines(t, [P], True, 0, th, cv2.LINE_AA, shift=3); cv2.fillPoly(fill, [P], 255, shift=3)
    cv2.polylines(line, [P], True, 255, th, shift=3)
    inner = cv2.erode(fill, np.ones((2 * th + 1, 2 * th + 1), np.uint8)) > 0
    return t.astype(np.float32), cv2.dilate(fill, np.ones((3, 3), np.uint8)), inner, line > 0


ARROWS = [arrow(h) for h in (14, 17, 20, 22, 24, 28, 34, 40, 48, 56)]   # 녹화를 창 안에 줄여 넣은 강의는 커서도 작고, 확대한 강의는 크다


def cursor(full, spots):
    """커서 끝점 (x, y, 점수): spots(1920 px 점) 둘레에서만 찾는다 (화면 전체는 한 장 1.8초라 느리다).
    모양 맞춤 점수에 더해 '몸통이 고르게 밝고 테보다 훨씬 밝다'를 확인한다 (버튼·글자를 커서로 잘못 잡지 않게).
    shortcut: 흔한 흰 화살표만 찾는다, 손가락·I 커서·검은 맥 커서는 못 찾는다 → 필요하면 틀을 늘린다."""
    best = (0, 0, -1.0)
    for sx, sy in spots:
        x0, y0 = max(0, int(sx) - 60), max(0, int(sy) - 70)
        roi = full[y0:y0 + 160, x0:x0 + 150].astype(np.float32)
        for t, m, inner, line in ARROWS:
            if roi.shape[0] < t.shape[0] or roi.shape[1] < t.shape[1]:
                continue
            r = cv2.matchTemplate(roi, t, cv2.TM_CCOEFF_NORMED, mask=m); r[~np.isfinite(r)] = -1
            _, mx, _, (x, y) = cv2.minMaxLoc(r)
            if mx <= best[2]:
                continue
            patch = roi[y:y + t.shape[0], x:x + t.shape[1]]
            if patch[inner].mean() - patch[line].mean() > 80 and patch[inner].std() < 30:
                best = (x0 + x + 1.5, y0 + y + 1.5, mx)
    return best


def boxes(mask, min_area):
    n, _, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    return [tuple(st[i, :4]) + (st[i, 4],) for i in range(1, n) if st[i, 4] >= min_area]


def spotlight(prev, cur):
    """바깥이 어두워지고 남은 밝은 네모 (x, y, w, h) 작은 해상도. 없으면 None.
    어두워진 곳의 테두리 안에서, 어두워진 곳보다 확실히 밝고 어두워지지 않은 네모 덩어리."""
    dark = (prev.astype(np.int16) - cur) > 12
    if dark.mean() < .2:
        return None
    ys, xs = np.nonzero(dark)
    x0, x1, y0, y1 = np.percentile(xs, 1), np.percentile(xs, 99), np.percentile(ys, 1), np.percentile(ys, 99)
    bright = (cur > np.percentile(cur[dark], 75) + 25) & ~dark
    inside = np.zeros_like(dark); inside[int(y0):int(y1) + 1, int(x0):int(x1) + 1] = True
    bright = cv2.morphologyEx(cv2.morphologyEx((bright & inside).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    best = None
    for x, y, w, h, a in boxes(bright, SW * SH * .01):
        if a / (w * h) > .5 and w * h < SW * SH * .45 and (best is None or a > best[4]):
            best = (x, y, w, h, a)
    return best and best[:4]


def change_box(d):
    """일부만 바뀐 곳: 가장 큰 덩어리와 그 가까이 있는 덩어리를 합친 네모 (작은 해상도)."""
    m = cv2.dilate(d.astype(np.uint8), np.ones((7, 7), np.uint8))
    bs = sorted(boxes(m, 40), key=lambda b: -b[4])
    if not bs:
        return None
    x0, y0, x1, y1 = bs[0][0], bs[0][1], bs[0][0] + bs[0][2], bs[0][1] + bs[0][3]
    for x, y, w, h, _ in bs[1:]:
        if x < x1 + 10 and x + w > x0 - 10 and y < y1 + 10 and y + h > y0 - 10:
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x + w), max(y1, y + h)
    return x0, y0, x1 - x0, y1 - y0


def text_blocks(img):
    """글자 덩어리 네모 목록 (작은 해상도): 밝기 경사 → 가로로 잇기 → 덩어리."""
    g = cv2.morphologyEx(img, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8))
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((5, 11), np.uint8))
    return [bx[:4] for bx in boxes(b > 0, 30) if bx[2] * bx[3] < SW * SH * .3]


def snap(r, blocks, cap=.45):
    """r 과 많이 겹치는 글자 덩어리까지 넓힌다 (덩어리 일부만 잘리지 않게). 너무 커지면 그대로."""
    x0, y0, x1, y1 = r[0], r[1], r[0] + r[2], r[1] + r[3]
    for x, y, w, h in blocks:
        ov = max(0, min(x1, x + w) - max(x0, x)) * max(0, min(y1, y + h) - max(y0, y))
        if ov > .3 * w * h:
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x + w), max(y1, y + h)
    return (x0, y0, x1 - x0, y1 - y0) if (x1 - x0) * (y1 - y0) < SW * SH * cap else tuple(r)


def full_px(r, pad=12):
    """작은 해상도 네모 → 1920x1080 px, 여백 pad, 화면 안으로."""
    x0, y0 = max(0, r[0] * K - pad), max(0, r[1] * K - pad)
    x1, y1 = min(1920, (r[0] + r[2]) * K + pad), min(1080, (r[1] + r[3]) * K + pad)
    return dict(x=round(x0), y=round(y0), w=round(x1 - x0), h=round(y1 - y0))


def iou(a, b):
    ix = max(0, min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]))
    iy = max(0, min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]))
    i = ix * iy
    return i / (a["w"] * a["h"] + b["w"] * b["h"] - i) if i else 0.0


def core(s):
    s = re.sub(r"[^\w%]", "", s)
    return JOSA.sub("", s) if len(s) > 2 else s


def ocr(pngs):
    """Windows 내장 OCR (analyze/ocr_win.ps1, 설치·외부 전송 없음). {파일이름: [(글자, x0, y0, x1, y1)]}"""
    if not pngs:
        return {}
    ps = Path(__file__).resolve().parents[1] / "analyze" / "ocr_win.ps1"
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps), str(Path(pngs[0]).parent)],
                       capture_output=True, encoding="utf-8")
    if r.returncode:
        print("OCR 실패 (speech 신호 없이 계속):", r.stderr[-300:], file=sys.stderr)
        return {}
    out = {}
    for j in map(json.loads, filter(None, r.stdout.splitlines())):
        out[j["file"]] = [(l["text"], l["x0"], l["y0"], l["x1"], l["y1"]) for l in (j.get("lines") or [])]
    return out


def blur(f):
    return cv2.GaussianBlur(f, (3, 3), 0)


def no_cursor(d, pts):
    """커서가 움직인 자국은 변화가 아니다."""
    for p in pts:
        if p:
            x, y = int(p[0] / K), int(p[1] / K); d[max(0, y - 3):y + 9, max(0, x - 3):x + 7] = False
    return d


def scan(video, t0, t1):
    """프레임을 한 번 읽는다 → (한 칸마다 바뀐 비율, 커서 자취 [(t, (x, y) | None)], 작은 프레임)."""
    frac, track, small = [0.0], [], []
    prev = pc = None
    for i, (s, full) in enumerate(zip(decode(video, t0, t1, (SW, SH)), decode(video, t0, t1, (1920, 1080)))):
        small.append(s)
        d = cv2.absdiff(blur(s), blur(prev if prev is not None else s)) > 14
        spots = ([pc] if pc else []) + [((x + w / 2) * K, (y + h / 2) * K) for x, y, w, h, a in sorted(boxes(d, 1), key=lambda b: -b[4]) if a <= 40][:6]
        cx, cy, cs = cursor(full, spots)
        c = (cx, cy) if cs > .5 else None
        track.append((round(t0 + i / FPS, 2), c))
        if prev is not None:
            frac.append(float(no_cursor(d, (c, pc)).mean()))
        prev, pc = s, c
    return frac, track, small


def events(frac, track, small, t0):
    """바뀌는 칸이 이어진 묶음 하나 = 사건 하나. 바뀌기 전 프레임과 다 바뀐 뒤 프레임을 비교해 나눈다:
    screen(통째로 바뀜·오래 움직임) / spotlight(바깥만 어두워짐) / change(일부만 바뀜, 네모 r)."""
    out, i, n = [], 1, len(frac)
    while i < n:
        if frac[i] <= TINY:
            i += 1; continue
        j = i
        while j + 1 < n and (frac[j + 1] > TINY or (j + 2 < n and frac[j + 2] > TINY)):   # 한 칸 쉬어도 같은 사건
            j += 1
        k = i                                                      # 긴 묶음 안에서도 강조 상자가 켜지는 순간을 따로 찾는다 (어두워지는 데 0.4초 안팎)
        while k <= j:
            if frac[k] > .1 and (sp := spotlight(small[k - 1], small[min(k + 3, n - 1)])):
                out.append(dict(t=round(t0 + k / FPS, 2), t_end=round(t0 + min(k + 3, j) / FPS, 2), i=k, i_end=min(k + 3, j), kind="spotlight", r=sp))
                k += 4
            else:
                k += 1
        a, b = small[i - 1], small[min(j + 2, n - 1)]
        d = no_cursor(cv2.absdiff(blur(a), blur(b)) > 14, (track[i - 1][1], track[min(j + 2, n - 1)][1]))
        e = dict(t=round(t0 + i / FPS, 2), t_end=round(t0 + j / FPS, 2), i=i, i_end=j)
        if (j - i + 1) / FPS > 3.0 or d.mean() > SCENE or max(frac[i:j + 1]) > .6:
            sp = spotlight(a, b)
            if sp and any(o["kind"] == "spotlight" and o["i"] >= i for o in out):
                i = j + 1; continue                              # 위에서 이미 잡았다
            e.update(kind="spotlight", r=sp) if sp else e.update(kind="screen", r=None)
        elif d.mean() > TINY and (r := change_box(d)):
            e.update(kind="change", r=r)
        else:
            i = j + 1; continue                                  # 바뀌었다가 되돌아옴(깜빡임·호버)
        out.append(e); i = j + 1
    return sorted(out, key=lambda e: e["t"])


def dwells(track, still_px=15, min_s=.8, moved_px=60):
    """커서가 크게 움직인 뒤 min_s 이상 멈춘 자리 [(t, x, y)]."""
    out, i, last = [], 0, None
    pts = [(t, c) for t, c in track if c]
    while i < len(pts):
        j = i
        while j + 1 < len(pts) and np.hypot(pts[j + 1][1][0] - pts[i][1][0], pts[j + 1][1][1] - pts[i][1][1]) < still_px and pts[j + 1][0] - pts[j][0] < .5:
            j += 1
        t, (x, y) = pts[i]
        if pts[j][0] - t >= min_s and (last is None or np.hypot(x - last[0], y - last[1]) > moved_px):
            out.append((t, x, y)); last = (x, y)
        i = j + 1
    return out


def find(evs, track, small, video, t0, t1, words=None, use_ocr=True, workdir=None):
    """후보 목록 [{t, x, y, w, h, why, conf}] (녹화 시각, 1920x1080 px). evs 는 events() 결과."""
    blocks_at = {}

    def blocks(i):
        if i not in blocks_at:
            blocks_at[i] = text_blocks(small[min(i, len(small) - 1)])
        return blocks_at[i]

    cands = []
    for e in evs:
        if e["kind"] == "change":
            settled = min(e["i_end"] + 3, len(small) - 1)           # 바뀐 뒤 0.6초 화면의 글자 덩어리
            r = snap(e["r"], blocks(settled))
            if r[2] * r[3] > SW * SH * .45 or r[2] * r[3] < 60:
                continue
            cands.append(dict(t=e["t"], **full_px(r), why=["change"], end=e["t_end"]))
        elif e["kind"] == "spotlight":
            cands.append(dict(t=e["t"], **full_px(e["r"], pad=8), why=["spotlight"], end=e["t_end"]))
    for t, x, y in dwells(track):
        ch = [c for c in cands if "change" in c["why"] and 0 <= c["t"] - t <= 1.2 and c["x"] - 60 <= x <= c["x"] + c["w"] + 60 and c["y"] - 60 <= y <= c["y"] + c["h"] + 60]
        if ch:
            ch[0]["why"].append("click")
            continue
        i = min(int((t - t0) * FPS), len(small) - 1)
        r = snap((x / K - 30, y / K - 15, 60, 30), blocks(i))
        cands.append(dict(t=t, **full_px(r), why=["dwell"], end=t))
    if words:
        cands += speech(video, t0, t1, words, evs, use_ocr, workdir, blocks, small)
    return cands


def speech(video, t0, t1, words, evs, use_ocr, workdir, blocks, small):
    """말한 단어 = 화면 글자 → 그 글자 덩어리. 화면마다(바뀐 뒤 0.6초) 한 장 OCR (workdir/ocr.json 에 남겨 다시 쓰기)."""
    if not use_ocr:
        return []
    marks = sorted({t0} | {e["t_end"] for e in evs if e["kind"] != "change" or e["r"][2] * e["r"][3] > SW * SH * .05})
    d = Path(workdir or tempfile.mkdtemp(prefix="zone_find_")); d.mkdir(parents=True, exist_ok=True)
    cache = d / "ocr.json"
    lines = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    shots, todo = [], d / "todo"
    for m in marks:
        ts = min(m + .6, t1 - .1)
        f = d / f"k{ts:09.2f}.png"
        shots.append((ts, f))
        if f.name not in lines:
            todo.mkdir(exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ts:.3f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=1920:1080", str(todo / f.name)], check=True)
    if todo.exists():
        new = ocr(sorted(todo.glob("*.png")))
        lines.update(new)
        for f in todo.glob("*.png"):
            f.replace(d / f.name)
        todo.rmdir()
        cache.write_text(json.dumps(lines, ensure_ascii=False), encoding="utf-8")
    return match_words(words, [(ts, f.name) for ts, f in shots], lines, t0, t1, blocks, small)


def match_words(words, shots, lines, t0, t1, blocks, small):
    """shots = [(시각, 파일이름)], lines = {파일이름: [(글자, x0, y0, x1, y1)]}.
    OCR 한 화면들 30% 넘게(최소 3장)에 나오는 흔한 단어(이번 표본의 '제주')는 버린다.
    한 화면에 맞는 줄이 여럿이면 앞뒤로 말한 단어가 2개 이상 이어서 들어 있는 줄만 쓴다(없으면 버림).
    shortcut: 커서에 가까운 줄 고르기·'3번 넘게 말한 단어' 거르기는 정답 C·D 에서 효과가 없어 뺐다
    (research/findings/2026-12-23_zone_find.md 2·3차). 표본이 늘면 다시 본다."""
    seen = {}
    for _, n in shots:                # 여러 화면에 같은 자리로 계속 있는 글자(제목줄·단계 표시)는 화면 틀이다 → 뺀다
        for txt, x0, y0, x1, y1 in lines.get(n, []):
            seen.setdefault((core(txt), round(x0 / 40), round(y0 / 40)), set()).add(n)
    chrome = {k for k, v in seen.items() if len(v) > max(2, len(shots) * .3)}
    hit = lambda ws, txt: any(ws == x or (ws in x or x in ws) and min(len(x), len(ws)) >= 2 for x in map(core, txt.split()))
    def run(i, txt):                  # 말한 단어 i 를 포함해 이 줄에 이어서 들어 있는 말한 단어 수 (4초 안)
        has = lambda k: 0 <= k < len(words) and abs(words[k]["s"] - words[i]["s"]) < 4 and len(core(words[k]["w"])) >= 2 and hit(core(words[k]["w"]), txt)
        a = b = i
        while has(a - 1): a -= 1
        while has(b + 1): b += 1
        return b - a + 1

    out = []
    for j, w in enumerate(words):
        ws = core(w["w"])
        if len(ws) < 2 or not t0 + .5 <= w["s"] <= t1 - .5:
            continue
        if sum(any(hit(ws, l[0]) for l in lines.get(n, [])) for _, n in shots) > max(2, len(shots) * .3):
            continue
        n = ([s for s in shots if s[0] <= w["s"] + .6] or shots[:1])[-1][1]
        ok = [l for l in lines.get(n, []) if (core(l[0]), round(l[1] / 40), round(l[2] / 40)) not in chrome and hit(ws, l[0])]
        if len(ok) > 1:
            ok = [max(ok, key=lambda l: run(j, l[0]))]
            if run(j, ok[0][0]) < 2:
                continue
        if not ok:
            continue
        txt, x0, y0, x1, y1 = ok[0]
        i = min(int((w["s"] - t0) * FPS), len(small) - 1)
        r = snap((x0 / K, y0 / K, (x1 - x0) / K, (y1 - y0) / K), blocks(i), cap=.25)
        out.append(dict(t=round(w["s"], 2), **full_px(r), why=["speech"], end=w["s"], said=w["w"].strip(), seen=txt))
    return out


def score(cands, t0, t1):
    """같은 자리·비슷한 때의 후보를 합치고 확신도를 매긴다."""
    cands = sorted(cands, key=lambda c: c["t"])
    groups = []
    for c in cands:
        for g in groups:
            if abs(c["t"] - g["t"]) <= 2.0 and (iou(c, g) > .25 or (g["x"] <= c["x"] + c["w"] / 2 <= g["x"] + g["w"] and g["y"] <= c["y"] + c["h"] / 2 <= g["y"] + g["h"])):
                g["why"] += [w for w in c["why"] if w not in g["why"]]
                if "speech" in c["why"]:
                    g.setdefault("said", c.get("said")); g["t_said"] = min(g.get("t_said", c["t"]), c["t"])
                break
        else:
            groups.append(dict(c))
    for g in groups:
        g["conf"] = round(1 - np.prod([1 - W8[w] for w in g["why"]]), 2)
        area = g["w"] * g["h"] / (1920 * 1080)
        if area > .3:
            g["conf"] = round(g["conf"] * .6, 2); g["why"].append("큼")
        g["t"] = round(min(g["t"], g.get("t_said", g["t"])), 2)   # 말이 화면보다 먼저면 말한 때부터
    return groups


def need(z):
    """zone_zoom 이 이 구역에 요구하는 최소 길이: 이동(0.5~1초, 같은 식) + 머무름 HOLD_S."""
    (sc, x, y), _ = fit(z, None)
    return min(1.0, max(0.5, 0.4 + math.hypot(x - 960, y - 540) * sc / 2400)) + HOLD_S + .05


def plan(cands, t0, t1, cuts, shift=0.0):
    """zone_zoom 묶음 [{t0,t1,items}] 과 review 목록. 확신 높은 것부터 자리를 잡는다.
    구역마다 자기 묶음: 전체 OVERVIEW_S → 구역 → 다음 화면 전환(또는 HOLD_MAX 뒤)에 원래대로.
    cuts = 화면 전환 [(시작, 끝)] (숫자 하나면 시작=끝). 전환 직전 (이동+머무름) 안에서는 확대하지 않는다
    (12-23 완성본: 확대 0.37초 뒤 전환에서 한 프레임에 되돌아가는 깜빡임 5곳). 전환 직후는 DELAY_MAX>0 일 때만 늦춘다."""
    spans = [(u, u) if isinstance(u, (int, float)) else tuple(u) for u in cuts]
    take, review = [], []
    for c in sorted(cands, key=lambda c: (-c["conf"], c["t"])):
        z = {k: c[k] for k in ("t", "x", "y", "w", "h", "conf", "why")} | ({"said": c["said"]} if c.get("said") else {})
        end = min([u for u, _ in spans if u > c["t"] + .3] + [t1, c["t"] + HOLD_MAX])
        after = max([e for u, e in spans if u <= c["t"] + .3], default=-math.inf)
        a = c["t"] - OVERVIEW_S
        why = None
        if c["conf"] < CONF_OK:
            why = f"확신 {c['conf']} < {CONF_OK}"
        elif a < t0:
            why = "구간 시작과 너무 가깝다"
        elif fit(z, None)[0][0] < 1.15:
            why = f"구역이 커서(또는 길쭉해서) x{fit(z, None)[0][0]:.2f} 밖에 확대되지 않는다"
        elif end - c["t"] < need(z):
            why = f"{end - c['t']:.1f}초 뒤 화면이 바뀐다 (확대·머무름에 {need(z):.1f}초 필요)"
        elif DELAY_MAX and c["t"] - after < need(z) and (after + need(z) - c["t"] > DELAY_MAX or end - after - need(z) < need(z)):
            why = f"화면 전환이 {max(0.0, c['t'] - after):.1f}초 전에 끝났다 (새 화면을 {need(z):.1f}초는 전체로 보여 준다)"
        elif any(a < e and s < end for s, e, _ in take):
            why = "더 확실한 구역과 시간이 겹친다"
        if not why and DELAY_MAX and c["t"] - after < need(z):          # 전환 직후면 새 화면을 먼저 보여 주고 늦게 들어간다 (DELAY_MAX 까지)
            z = {**z, "t": round(after + need(z), 2), "delayed": round(after + need(z) - c["t"], 2)}
            a = z["t"] - OVERVIEW_S
            if a < t0 or any(a < e and s < end for s, e, _ in take):
                why = "전환 뒤로 미루니 다른 구역과 겹친다"
        if why:
            review.append({**z, "t": round(z["t"] + shift, 2), "review": why})
        else:
            take.append((a, end, z))
    groups = []
    for a, end, z in sorted(take, key=lambda x: x[0]):
        g0 = max(groups[-1]["t1"] - shift if groups else t0, a - .4)
        groups.append(dict(t0=round(g0 + shift, 2), t1=round(end + shift, 2), items=[{**z, "t": round(z["t"] + shift, 2)}]))
    return groups, sorted(review, key=lambda r: r["t"])


def in_area(cands, area):
    """녹화 화면 자리(x, y, w, h) 밖(제목줄·단계 표시 같은 덧붙인 글자)에 가운데가 있는 후보는 버리고, 나머지는 그 안으로 자른다."""
    if not area:
        return cands
    X, Y, W, H = area; out = []
    for c in cands:
        if X <= c["x"] + c["w"] / 2 <= X + W and Y <= c["y"] + c["h"] / 2 <= Y + H:
            x0, y0, x1, y1 = max(X, c["x"]), max(Y, c["y"]), min(X + W, c["x"] + c["w"]), min(Y + H, c["y"] + c["h"])
            out.append({**c, "x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--t0", type=float, required=True); ap.add_argument("--t1", type=float, required=True)
    ap.add_argument("--words"); ap.add_argument("--shift", type=float, default=0.0); ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--area", help="녹화 화면 자리 x,y,w,h (1920 기준). 바깥 글자(제목·단계 표시)는 후보에서 뺀다")
    ap.add_argument("-o", required=True)
    a = ap.parse_args()
    words = json.loads(Path(a.words).read_text(encoding="utf-8")) if a.words else None
    out = Path(a.o); out.parent.mkdir(parents=True, exist_ok=True)
    groups, review, cands = zones(a.video, a.t0, a.t1, words, not a.no_ocr, a.shift, out.with_suffix(".ocr"),
                                  [float(v) for v in a.area.split(",")] if a.area else None)
    out.write_text(json.dumps(groups, ensure_ascii=False, indent=1), encoding="utf-8")
    out.with_name(out.stem + "_review.json").write_text(json.dumps(review, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"저장: {out} (구역 {len(groups)}개) · review {len(review)}개 → {out.stem}_review.json")
    for g in groups:
        z = g["items"][0]; print(f"  {z['t']:8.2f}  x{z['x']} y{z['y']} {z['w']}x{z['h']}  conf {z['conf']}  {'+'.join(z['why'])}")


def zones(video, t0, t1, words=None, use_ocr=True, shift=0.0, workdir=None, area=None):
    """(zone_zoom 묶음, review, 전체 후보)."""
    frac, track, small = scan(video, t0, t1)
    evs = events(frac, track, small, t0)
    cuts = [(e["t"], e["t_end"]) for e in evs if e["kind"] == "screen"]
    cands = score(in_area(find(evs, track, small, video, t0, t1, words, use_ocr, workdir), area), t0, t1)
    groups, review = plan(cands, t0, t1, cuts, shift)
    return groups, review, cands


if __name__ == "__main__":
    main()
