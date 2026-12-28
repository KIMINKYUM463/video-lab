"""overlapqc — 완성 영상에서 '글자 가림·잘림' 후보 시각을 찾는다 (편집 프로그램 qc.json 이 못 보는 결함).

찾는 것 (2026-12-23 업로드 검수 5편에서 반복된 결함):
  (a) overlap  카드·배너·자막이 장표/본문 글자를 덮음 (글자 위에 글자, 덮개 밖으로 삐져나온 글자 조각)
  (b) clip     글자가 화면 가장자리 밖으로 잘림 (제목 확대로 양옆 잘림 등)
  (c) badge    번호 원(배지)이 제목 첫 글자를 덮음

입력: 완성 mp4 (읽기만). 출력: <work>/<영상이름>/overlapqc.json + overlapqc_frames/<종류>_<초>.jpg (후보 프레임)
      work = 환경변수 OVERLAPQC_WORK > VLAB_WORK > lab/../lab-work

사용:
  python analyze/overlapqc.py VIDEO [--fps 2] [--t0 0 --t1 0] [--no-frames]
  python analyze/overlapqc.py VIDEO --regroup --min-spread 10   # 재스캔 없이 overlapqc_raw.jsonl 로 문턱만 바꿔 다시 묶기
  python analyze/overlapqc.py VIDEO --logo 0.06                 # 로고-자막 접촉 후보 켜기(기본 꺼짐)
  python analyze/overlapqc.py VIDEO --at 290.0                  # 한 시각만 진단(검출기별 수치 출력)
  python analyze/overlapqc.py VIDEO --sub-swap                  # 여행쇼핑 형식(폭이 바뀌는 자막 상자): 자막 문장 교체 제외
  python analyze/overlapqc.py VIDEO --max-rin 0.95              # AI윙스랩 녹화 창 형식: 움직인 창 안 변화 제외
설정: --min-score 3(경계를 가로지른 획 수) --min-spread 8(그 획이 퍼진 16px 칸 수) --max-gap 2(배지-글자 빈칸 px)
출력 json: candidates[{type, t0, t1, n, score, at, frame, ...}], settings, count. 원자료 overlapqc_raw.jsonl
      (샘플마다 ov·bd·cl·cam. cam 이 없는 예전 raw 를 --regroup 하면 카메라 제외는 적용 안 됨).

방법 (CPU, 960x540 으로 줄여 0.5초 간격, 23분 영상 약 6분):
  overlap  시간 전후 비교. 바뀐 영역 M(화면 아래쪽, 폭 0.2W 이상, 높이 0.3H 이하) 경계를 가로지르는 획 중
           바깥(안 바뀐 쪽)은 그대로이고 안쪽만 생기거나 사라진 것 = 덮개가 글자 위에 올라옴/걷힘.
           점수 ≥3 이고 그 획들이 8칸(16px) 이상에 퍼져야 후보. 카메라 장면(옆 픽셀 같은 비율 <0.65)·로고 영역은 뺀다.
  badge    허프 원 → 채워진 단색 원 + 가운데 숫자(구멍 색이 바탕과 같으면 글자 'ㅇ'·'0' 으로 보고 제외)
           → 원 채움 끝과 첫 글자 사이 빈칸 2px 이하면 후보. 같은 반지름 배지가 같은 줄/열에 하나 더 있어야 하고,
           화면 아래 22%(자막 띠)는 뺀다. 정상 배지는 8px 이상 띄운다(12-25 5:25, 12-26 4:10).
  clip     frame: 화면 끝 2px 열에 글자 획이 90px 안에서 3번 이상 걸치고 안쪽으로 이어짐.
           panel: 글자 덩어리 끝 열이 획 4개 이상을 자르고 밖은 비었으며, 다른 줄 가로선 2개 이상이 같은 열에서 끝남.
           border: 보이는 패널 세로 테두리(150px 이상)에 같은 글줄이 양쪽 다 잘려 붙음(12-24 13:43 시연 제목).
  logo     (선택) 화면 왼쪽 아래 로고 둘레 1~4px 에 닿은 획 비율 ≥ 문턱. 12-24 로고가 자막 첫 글자를 덮은 곳 0.08~0.14.
  같은 종류 후보가 3초 안에 이어지면 한 구간으로 묶는다. overlap 외에는 2샘플(1초) 미만 구간을 버린다.
  제외 규칙(2026-12-23 3차, 업로드된 4편 재검수 틀림 원인):
    overlap  가로지른 획 중 바깥 부분이 두 프레임 모두에 있는 것의 퍼짐(spread2) ≥ 5 → 빈 곳 위에서 페이드로 나타나고 사라지는 배너 제외
    overlap  (2차) 바뀐 덩어리를 두 프레임 공통의 곧은 선이 왼·오른·아래 세 변에서 bbox 길이의 0.8 이상 둘러싸면(win ≥ 0.8)
             녹화 창 안쪽 변화(스크롤·타이핑·페이지 전환) → 제외. 창 테두리를 넘어 걸친 자막·배너는 win 이 작다(9편 진짜 가림 ≤0.59).
             cam 처럼 win 이 없는 예전 raw 를 --regroup 하면 이 제외는 적용 안 됨.
    overlap  (3차, 2026-12-29, 기본) band·fill: 두 프레임 공통 가로선이 bbox 위·아래를 bbox 폭 0.85 이상 바짝(6px) 감싸고
             bbox 바탕색(LAB 중앙값) 변화 ≤10 = 그대로 있는 배너·자막 띠 안 글자만 바뀜(글자 애니메이션·자막 교체) → 제외.
             덮개가 새로 오면 바탕색이 바뀐다(12-21-21 18:23 알약 fill 227).
    overlap  (3차, 선택 --sub-swap) band_c·fill_c: 위와 같되 bbox 가운데 절반 폭에서 잼 → 문장 길이따라 폭이 바뀌는 자막 상자 교체(여행쇼핑 형식).
             AI윙스랩 형식에서는 자막이 장표 각주를 덮은 채 문장만 바뀌는 맞은 후보(12-21-21 12:26.5)까지 지워서 기본은 끔.
    overlap  (3차, 선택 --max-rin 0.95) rin: 두 프레임 가장자리 '합집합'으로 창 사각형(폭≥0.4W, 높이≥0.45H, 네 변 0.9 이상 끊김 없는 선)을
             찾아 bbox 가 그 안에 든 비율. 창 테두리가 움직이거나 한 프레임에만 보여 win 이 0 이 된 녹화 창 안 변화를 뺀다.
             AI윙스랩 9편 진짜 가림 최대 0.85. 여행쇼핑 형식은 장표 자체가 점선 테두리 판이라 카드가 표 행을 덮는 맞은 결함도 0.96~0.98 → 기본 끔.
             자막이 창 아래 테두리를 반쯤 넘는 녹화 위 자막(12-26 10:35.5·11:54, 0.68~0.72)은 같은 모양의 진짜 면책 가림과 구별이 안 된다.
             rin·band·fill 이 없는 예전 raw 를 --regroup 하면 3차 제외는 적용 안 됨.
    badge    같은 반지름 원이 같은 줄에서 6r 안에 붙어 나란하면(앞뒤 10초 안 한 번이라도) 탭·칩·체크박스 줄 → 제외
    clip     카메라 장면(camera_scene: graphic_ratio<0.65 이고 살색 덩어리 ≥4%) 샘플은 clip 검사 제외(책장 책등·판서 글씨).
             하단 흐르는 글 띠는 아래 8% 를 검사하지 않아 원래 제외된다(12-21-07 속보 띠 0.955~0.985H).

적용 조건: 16:9 설명·강의 영상(장표+카드+자막), AI윙스랩 렌더 형식. 여행쇼핑 형식은 --sub-swap 을 켠다(2026-12-29 3편 측정).
          다른 템플릿은 로고 위치·자막 띠 높이를 다시 재야 한다.
한계: 덮개와 장표가 같은 프레임에 함께 나타나 끝까지 같이 있으면 overlap 을 못 잡는다. 화면 녹화 내용 변화·자막 교체가
      모양 근처에서 나면 overlap 오탐. 녹화 화면을 패널에 잘라 넣은 것(의도된 crop)도 border 로 잡힌다.
      글자 의미(OCR)는 보지 않는다. 결과는 '후보'이며 사람이 프레임을 보고 확정한다.
검증: 2026-12-23~27 완성본 5편, 검수 high 13건 재현 13/13 (lab/research/findings/2026-12-23_overlapqc.md).
테스트: python tests/test_overlapqc.py (합성 정답). OVERLAPQC_REAL=1 이면 실제 영상(OVERLAPQC_SRC) 검수 시각 재현까지.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path
import numpy as np
import cv2

LAB = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("OVERLAPQC_WORK") or os.environ.get("VLAB_WORK") or (LAB.parent / "lab-work"))
W, H = 960, 540


def probe(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(video)],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    j = json.loads(r.stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return {"duration": float(j["format"]["duration"]), "width": v["width"], "height": v["height"]}


def frames(video, fps=2.0, t0=0.0, t1=0.0):
    """(t, bgr 960x540) 를 fps 간격으로. ffmpeg 파이프, 메모리는 한 장씩."""
    cmd = ["ffmpeg", "-v", "error"]
    if t0:
        cmd += ["-ss", str(t0)]
    cmd += ["-i", str(video)]
    if t1:
        cmd += ["-t", str(t1 - t0)]
    cmd += ["-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n, k = W * H * 3, 0
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield round(t0 + k / fps, 3), np.frombuffer(b, np.uint8).reshape(H, W, 3)
            k += 1
    finally:
        p.stdout.close()
        p.wait()


# ---------- (a) overlap: 전후 비교 ----------
def _small(bgr):
    g = cv2.cvtColor(cv2.resize(bgr, (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(g, (3, 3), 0)


def graphic_ratio(bgr):
    """옆 픽셀과 RGB 가 정확히 같은 비율. 장표(평평한 그래픽) 0.69~0.83, 카메라 화면 0.52~0.60 (12-23·26 실측)."""
    return float((bgr[:, 1:] == bgr[:, :-1]).all(2).mean())


def overlap_event(prev, cur, diff_thr=18, ring=4, min_graphic=0.65, max_h=0.3):
    """이웃 두 샘플(960x540 BGR) → None 또는 {kind, score, bbox}. 계산은 480x270.
    바뀐 영역을 덩어리별로 보고, 아래쪽(중심 y>0.55H)·폭 ≥0.2W·높이 ≤max_h·H 인 덩어리(카드·자막 크기)만 덮개 후보.
    score = 그 덩어리 경계를 가로지르는 획 조각 수 (경계 밖 획은 그대로, 안쪽 이어진 부분만 생김/사라짐).
    카메라 장면(graphic_ratio < min_graphic)은 사람 움직임이 바뀐 영역을 만들어 끈다."""
    if graphic_ratio(cur) < min_graphic:
        return None
    a, b = _small(prev), _small(cur)
    h, w = a.shape
    D = (cv2.absdiff(a, b) > diff_thr).astype(np.uint8)
    frac = D.mean()
    if frac < 0.002 or frac > 0.35:  # 변화 없음 / 장면 전환·줌
        return None
    Mall = cv2.morphologyEx(D, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(Mall, 8)
    Ea = cv2.Canny(a, 40, 120) > 0
    Eb = cv2.Canny(b, 40, 120) > 0
    Eraw = (Ea.copy(), Eb.copy())  # 로고 자리 지우기 전: 창·띠 선은 화면 왼쪽 끝까지 이어진다(12-22 자막 띠)
    for E in (Ea, Eb):  # 채널 로고 자리(왼쪽 아래·왼쪽 위)는 늘 그대로 있어 카드가 옆에 오면 '가로지름'으로 잘못 셌다
        E[int(0.86 * h):, :int(0.16 * w)] = False
        E[:int(0.1 * h), :int(0.16 * w)] = False
    k = lambda r: np.ones((2 * r + 1, 2 * r + 1), np.uint8)
    best = None
    for i in range(1, n):
        x, y, ww, hh, ar = st[i]
        # 아래쪽 덮개(카드·자막) 크기만. 위쪽 형광펜, 장표 전체가 새로 깔리는 큰 변화는 제외
        if ar < 30 or y + hh / 2 < 0.55 * h or ww < 0.2 * w or hh > max_h * h:
            continue
        M = (lab == i).astype(np.uint8)
        out_r = (cv2.dilate(M, k(ring)) > 0) & ~(cv2.dilate(M, k(1)) > 0)
        in_r = (cv2.erode(M, k(1)) > 0) & ~(cv2.erode(M, k(4)) > 0)  # 경계 안쪽 1~4px (덮개 테두리 선 자체는 피함)
        res = {}
        for name, E0, E1 in (("covered", Ea, Eb), ("revealed", Eb, Ea)):
            # E0 프레임에서: 안쪽 경계 획이 다른 프레임엔 없음(바뀜) + 바로 바깥에 이어지는 획(안 바뀜)
            gone = (E0 & in_r & ~(cv2.dilate(E1.astype(np.uint8), k(1)) > 0)).astype(np.uint8)
            cross = E0 & out_r & (cv2.dilate(gone, k(5)) > 0)
            sp = []
            # 두 번째 값: 바깥 획이 두 프레임 모두에 있는 것만(덮인 글줄의 안 덮인 부분). 빈 곳 위에서 배너가 페이드로 나타나거나
            # 사라질 때 배너 자기 글자 끝이 바뀐 영역 밖으로 살짝 나온 것은 한 프레임에만 있어 0~1 이 된다 (12-22 실측 11건)
            for cr in (cross, cross & (cv2.dilate(E1.astype(np.uint8), k(1)) > 0)):
                nc, cl, cst, _ = cv2.connectedComponentsWithStats(cr.astype(np.uint8), connectivity=8)
                # 퍼짐: 가로지른 조각이 놓인 서로 다른 16px(960 기준) 칸 수. 자막 띠 양 끝처럼 한두 곳만 닿으면 작다
                sp += [int(nc - 1), len({(int(c[0]) // 8, int(c[1]) // 8) for c in cst[1:, :2] + cst[1:, 2:4] // 2})]
            res[name] = tuple(sp)
        kind = max(res, key=lambda q: res[q][1])
        if best is None or res[kind][1] > best["spread"]:
            best = {"kind": kind, "score": res[kind][0], "spread": res[kind][1], "spread2": res[kind][3],
                    "other": res["revealed" if kind == "covered" else "covered"][0],
                    "frac": round(float(frac), 4), "win": in_window(Ea & Eb, x, y, ww, hh), "_b": (x, y, ww, hh),
                    "bbox": [int(x) * 2, int(y) * 2, int(x + ww) * 2, int(y + hh) * 2]}
    if best:  # (3차) 무거운 창·띠 특징은 고른 덩어리 하나에만
        x, y, ww, hh = best.pop("_b")
        d3 = np.ones((3, 3), np.uint8)
        best["rin"] = window_rect(cv2.dilate((Eraw[0] | Eraw[1]).astype(np.uint8), d3) > 0, x, y, ww, hh)
        S = cv2.dilate((Eraw[0] & Eraw[1]).astype(np.uint8), d3) > 0
        Lab = [cv2.cvtColor(f, cv2.COLOR_BGR2LAB) for f in (prev, cur)]
        fill = lambda x0, w0: round(float(np.linalg.norm(np.subtract(*[np.median(L[2 * y:2 * (y + hh), 2 * x0:2 * (x0 + w0)].reshape(-1, 3), 0) for L in Lab]))), 1)
        best["band"], best["fill"] = in_band(S, x, y, ww, hh), fill(x, ww)
        # _c: bbox 가운데 절반 폭. 자막 상자 폭이 문장 길이따라 바뀌어도 두 상자가 겹치는 곳(여행쇼핑 형식 자막 교체, --sub-swap)
        cx, cw = x + ww // 4, max(1, ww // 2)
        best["band_c"], best["fill_c"] = in_band(S, cx, y, cw, hh), fill(cx, cw)
    return best


def window_rect(U, x, y, ww, hh, cov=0.9, min_w=0.4, min_h=0.45, tol=3):
    """(3차) 바뀐 덩어리 bbox(480x270)를 둘러싸는 큰 창 사각형을 찾아 'bbox 중 그 사각형 안 비율'(0~1)을 돌려준다.
    U = 두 프레임 가장자리 합집합(팽창): 자막이 한 프레임에서 창 테두리를 가려도, 창이 1~2px 움직여도 선이 남는다.
    창 = 폭 ≥0.4W·높이 ≥0.45H, 네 변이 각 변 길이의 cov 이상 끊김 없이 선(카드 격자 바깥 윤곽은 줄 사이 틈 때문에 0.8~0.85 라 걸리지 않음,
    12-21-21 18:25.5). 옆 변 후보는 bbox 위쪽 40px 까지 이어지는 세로선(아래로 삐져나온 자막에 흔들리지 않게)."""
    h, w = U.shape
    vc = lambda c, a, b: U[a:b, c].mean() if U[a:b, c].size else 0.0
    hc = lambda r, a, b: U[r, a:b].mean() if U[r, a:b].size else 0.0
    up = max(0, y - 40)
    Ls = [c for c in range(0, min(w, x + tol + 1)) if vc(c, up, y + 2) >= 0.9][::-1][:12]
    Rs = [c for c in range(max(0, x + ww - tol - 1), w) if vc(c, up, y + 2) >= 0.9][:12]
    best = 0.0
    for L in Ls:
        for R in Rs:
            if R - L < min_w * w:
                continue
            Ts = [r for r in range(0, min(h, y + tol + 1)) if hc(r, L, R) >= cov][::-1][:6]
            Bs = [r for r in range(y + 1, h) if hc(r, L, R) >= cov]
            for T in Ts:
                for B in Bs:
                    if B - T >= min_h * h and vc(L, T, B) >= cov and vc(R, T, B) >= cov:
                        f = max(0, min(x + ww, R) - max(x, L)) * max(0, min(y + hh, B) - max(y, T)) / float(ww * hh)
                        best = max(best, f)
    return round(float(best), 3)


def in_band(S, x, y, ww, hh, m=6):
    """(3차) 두 프레임 공통 가로선이 bbox 위(y-m..y+2)와 아래(y+hh-3..y+hh+m)에서 bbox 폭을 덮는 비율 중 작은 쪽.
    1 에 가까우면 바뀐 곳이 그대로 있는 배너·자막 띠 안쪽(글자 애니메이션·자막 글 교체, 12-22 5:58 0.99)."""
    h = S.shape[0]
    top = max((S[r, x:x + ww].mean() for r in range(max(0, y - m), min(h, y + 3))), default=0.0)
    bot = max((S[r, x:x + ww].mean() for r in range(max(0, y + hh - 3), min(h, y + hh + m + 1))), default=0.0)
    return round(float(min(top, bot)), 3)


def in_window(S, x, y, ww, hh):
    """바뀐 덩어리(480x270 기준 bbox)를 두 프레임 모두에 있는 곧은 선(S = 두 프레임 공통 가장자리)이 왼·오른·아래에서
    둘러싸는 정도 = 세 변 중 가장 약한 변의 '선이 bbox 길이를 덮는 비율' 최댓값(0~1).
    녹화 창 안쪽에서 시작·끝나는 변화(스크롤·타이핑·페이지 전환)는 창 테두리가 세 변을 다 덮어 1 에 가깝고,
    창·패널 테두리를 넘어 걸친 자막·배너(12-26 13:38·13:51 면책 가림)는 한 변 이상이 밖이라 작다.
    아래 변은 bbox 아래 4px 위부터 찾는다(자막이 창 아래 테두리에 걸쳐 테두리 일부를 가리는 경우)."""
    h, w = S.shape
    Sd = cv2.dilate(S.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    lft = max((Sd[y:y + hh, c].mean() for c in range(x - 1, -1, -1)), default=0.0)
    rgt = max((Sd[y:y + hh, c].mean() for c in range(x + ww, w)), default=0.0)
    bot = max((Sd[r, x:x + ww].mean() for r in range(max(0, y + hh - 4), h)), default=0.0)
    return round(float(min(lft, rgt, bot)), 3)


def camera_scene(bgr, max_graphic=0.65, min_skin=0.04):
    """카메라(사람) 장면인가: 평평한 그래픽이 아니고(graphic_ratio<0.65) 살색 덩어리가 화면의 4% 이상.
    살색 = YCrCb 피부 범위 + HSV 채도 25~140 (빨간 사과처럼 채도 높은 녹화 화면 거르기, 12-23 17:29 사과 0.026).
    실측: 앵커·판서 카메라 0.036~0.16, 녹화·장표 0~0.026 (2026-12-21~27 9편 clip 후보 프레임). 화면 녹화 속 얼굴이 크면 오판할 수 있다."""
    if graphic_ratio(bgr) >= max_graphic:
        return False
    m = (cv2.inRange(cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb), (40, 138, 80), (235, 172, 125))
         & cv2.inRange(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV), (0, 25, 60), (25, 140, 255)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
    return n > 1 and st[1:, 4].max() >= min_skin * m.size


# ---------- (c) badge ----------
def badges(bgr, max_gap=2):
    """번호 원 목록 [{c:(x,y,r), gap}] (960x540 기준). gap = 원 오른쪽 끝에서 첫 글자 획까지 px."""
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    E = cv2.Canny(g, 40, 120)
    C = cv2.HoughCircles(cv2.GaussianBlur(g, (5, 5), 1.2), cv2.HOUGH_GRADIENT, dp=1, minDist=25,
                         param1=100, param2=16, minRadius=13, maxRadius=24)
    out = []
    if C is None:
        return out
    hh, ww = g.shape
    th = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    for cx, cy, r in C.reshape(-1, 3):
        cx, cy, r = float(cx), float(cy), float(r)
        if cx < 2 * r + 2 or cx > ww - 4 * r or cy < 2 * r + 2 or cy > hh - 2 * r - 2:
            continue
        sup = 0
        for t in th:  # 원 둘레 36점 중 ±2px 안에 가장자리가 있는 비율 (네모 체크박스·글자 'ㅇ' 거르기)
            for dr in (-2, -1, 0, 1, 2):
                px, py = int(round(cx + (r + dr) * np.cos(t))), int(round(cy + (r + dr) * np.sin(t)))
                if 0 <= px < ww and 0 <= py < hh and E[py, px]:
                    sup += 1
                    break
        sup /= len(th)
        y0, y1, x0, x1 = int(cy - 2 * r), int(cy + 2 * r) + 1, int(cx - 2 * r), int(cx + 2 * r) + 1
        L = lab[y0:y1, x0:x1]
        Y, X = np.mgrid[y0:y1, x0:x1]
        d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
        fill = L[(d >= r * 0.55) & (d <= r * 0.85)]
        fm = np.median(fill, 0)
        uni = float(np.mean(np.linalg.norm(fill - fm, axis=1) < 18))
        core = L[d <= r * 0.45]
        coff = np.linalg.norm(core - fm, axis=1) > 40
        digit = float(coff.mean())
        bg = np.median(L[(d >= r * 1.25) & (d <= r * 1.6) & (X < cx - r * 0.5)], 0)
        if sup < 0.7 or uni < 0.8 or np.linalg.norm(fm - bg) < 30 or not (0.03 < digit < 0.6):
            continue
        around = np.median(L[(d >= r * 1.25) & (d <= r * 2.0)], 0)
        if min(np.linalg.norm(np.median(core[coff], 0) - bg), np.linalg.norm(np.median(core[coff], 0) - around)) < 25:
            continue  # 가운데 구멍이 바깥 배경색 = 'ㅇ'·'원' 같은 굵은 글자 (12-23 실측 오탐 7개)
        row = lab[int(cy), int(cx):int(cx + 2 * r)]
        off = np.linalg.norm(row - fm, axis=1) > 30
        s = int(r * 0.7)
        r_e = int(np.argmax(off[s:])) + s if off[s:].any() else int(r)  # 채움색이 실제로 끝나는 곳
        band = lab[int(cy - 0.6 * r):int(cy + 0.6 * r) + 1, int(cx + r_e + 2):int(cx + 4 * r)]
        hit = (np.linalg.norm(band - bg, axis=2) > 40).mean(0) > 0.08
        gap = int(np.argmax(hit)) if hit.any() else 999
        out.append({"c": [int(cx), int(cy), int(r)], "gap": gap, "bad": gap <= max_gap})
    return out


# ---------- (b) clip: 화면 끝·패널 끝에서 잘린 글자 ----------
def _runs(col):
    col = col.astype(bool)
    return int(np.sum(col[1:] & ~col[:-1]) + col[0])


def _panel_edge(E, X, side, y0, y1, need=2):
    """글줄 밖 다른 줄에서 가로선(구분선·패널 테두리, 60px 이상)이 같은 열(±4px)에서 끝나는 곳이 need 개 이상인가
    = 보이지 않는 패널 경계 증거. 12-26 1:57 은 구분선 3개가 '5ᄇ' 잘린 열에서 같이 끝났다.
    굵은 제목 글꼴 끝(12-23 실측 오탐 13개)에는 없고, 선 1개만 맞는 우연(막대그래프·영수증 띠, 12-23 오탐 3개)은 need=2 로 거른다."""
    rows = []
    for y in range(E.shape[0]):
        if y0 - 4 <= y <= y1 + 4:
            continue
        for dx in range(-4, 5):
            x = X + dx
            if side == "right" and x - 60 >= 0 and x + 30 < W and E[y, x - 60:x].mean() > 0.9 and E[y, x + 4:x + 30].mean() < 0.1:
                rows.append(y)
                break
            if side == "left" and x - 30 >= 0 and x + 60 < W and E[y, x:x + 60].mean() > 0.9 and E[y, x - 30:x - 4].mean() < 0.1:
                rows.append(y)
                break
    return len([y for i, y in enumerate(rows) if i == 0 or y - rows[i - 1] > 6]) >= need  # 붙은 줄(같은 선 두께)은 하나로


def edge_clip(bgr, edge_runs=3, cut_runs=4):
    """잘린 글자 후보 [{where, side, x, y0, y1, runs}].
    T = 주변(31px 중앙값)보다 40 이상 밝거나 어두운 획 픽셀.
    where=frame: 화면 왼/오른쪽 끝 2px 열에 같은 글줄(세로 90px 안) 획이 edge_runs 번 이상 걸침.
    where=panel: 글 덩어리의 오른/왼 끝 열이 획 cut_runs 개를 같은 열에서 자르고(끝 열 획량 ≥ 앞 10열 최대의 0.6,
                 글줄 높이의 0.35 이상) 바로 바깥 3열은 비어 있음 = 보이지 않는 패널 경계에서 잘림(12-26 1:57 '5ᄇ').
                 정상 글자 끝은 안티앨리어싱으로 마지막 열 획이 얇아지고, 'ㅌ·E' 처럼 가로획이 같은 열에서 끝나도 3개라 cut_runs=4."""
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    T = (np.abs(g.astype(np.int16) - cv2.medianBlur(g, 31).astype(np.int16)) > 40).astype(np.uint8)
    T[:int(0.06 * H)] = 0
    T[int(0.92 * H):] = 0  # 로고·진행 막대·하단 흐르는 글 띠(12-21-07 속보 띠 0.955~0.985H) 줄 제외
    out = []
    for side, xs in (("left", slice(0, 2)), ("right", slice(W - 2, W))):
        col = T[:, xs].any(1)
        ys = np.flatnonzero(col[1:] & ~col[:-1]) + 1  # 획 시작 위치
        best = max((ys[(ys >= y) & (ys < y + 90)] for y in ys), key=len, default=[])
        inner = T[:, 2:14] if side == "left" else T[:, W - 14:W - 2]
        if len(best) >= edge_runs and inner[best.min():best.max() + 1].mean() > 0.08:
            out.append({"where": "frame", "side": side, "x": 0 if side == "left" else W - 1,
                        "y0": int(best.min()), "y1": int(best.max()), "runs": int(len(best))})
    E = cv2.dilate(cv2.Canny(g, 40, 120), np.ones((3, 1), np.uint8)) > 0
    # where=border: 보이는 패널 세로 테두리(150px 이상 곧은 선)에 안쪽 글자 획이 붙어 잘림 (12-24 13:43 시연 제목)
    Ev = cv2.dilate(cv2.Canny(g, 40, 120), np.ones((1, 3), np.uint8)) > 0
    for x in range(20, W - 20):
        col = Ev[:, x]
        if col.sum() < 150:
            continue
        nz = np.flatnonzero(col)
        if nz[-1] - nz[0] < 150 or col[nz[0]:nz[-1] + 1].mean() < 0.8:  # 곧은 세로선 (닿은 글자 때문에 끊긴 곳 20% 까지 허용)
            continue
        ya, yb = nz[0] + 10, nz[-1] - 10
        for side, inner, outer in (("right", slice(x - 5, x - 2), slice(x + 3, x + 6)), ("left", slice(x + 3, x + 6), slice(x - 5, x - 2))):
            ci = T[ya:yb, inner].any(1)
            ys = np.flatnonzero(ci[1:] & ~ci[:-1]) + 1
            best = max((ys[(ys >= y) & (ys < y + 90)] for y in ys), key=len, default=[])
            if len(best) < 2 or ci[best.min():best.min() + 90].sum() < 20:
                continue
            if not T[ya:yb, outer].any(1)[best.min():best.max() + 1].any():
                if not any(o["where"] == "border" and abs(o["x"] - x) < 6 for o in out):
                    out.append({"where": "border", "side": side, "x": int(x), "y0": int(ya + best.min()),
                                "y1": int(ya + best.max()), "runs": int(len(best))})
    # 한쪽 테두리만 닿은 것은 카메라 창 속 칠판 글씨·녹화 화면이 대부분(실측 5프레임 중 4) → 같은 글줄이 양쪽 테두리에서 다 잘린 것만
    bd = [o for o in out if o["where"] == "border"]
    def one_line(o, q):  # 양쪽이 같은 글줄이고, 그 줄 글자가 테두리 사이 폭의 60% 이상을 채움(녹화 화면 가장자리 글씨 거르기)
        ya, yb = max(o["y0"], q["y0"]) - 4, min(o["y1"], q["y1"]) + 4
        xa, xb = sorted((o["x"], q["x"]))
        return (q["side"] != o["side"] and yb - ya >= 12 and xb - xa > 200
                and T[ya:yb, xa + 3:xb - 2].any(0).mean() >= 0.6)
    keep = [o for o in bd if any(one_line(o, q) for q in bd)]
    out = [o for o in out if o["where"] != "border"] + keep
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(T, np.ones((3, 15), np.uint8)), 8)
    for i in range(1, n):
        x, y, w, h, _a = st[i]
        if h < 14 or h > 90 or w < 1.2 * h or x <= 2 or x + w >= W - 2:
            continue
        sub = T[y:y + h, x:x + w] & (lab[y:y + h, x:x + w] == i)
        cnt = sub.sum(0)
        nz = np.flatnonzero(cnt)
        for side, xe in (("right", nz[-1]), ("left", nz[0])):
            win = cnt[max(0, xe - 10):xe + 1] if side == "right" else cnt[xe:xe + 11]
            r = _runs(sub[:, xe])
            if r < cut_runs or cnt[xe] < 0.6 * win.max() or cnt[xe] < 0.35 * h:
                continue
            X = x + xe
            nb = T[y:y + h, X + 1:X + 4] if side == "right" else T[y:y + h, max(0, X - 3):X]
            if nb.sum() == 0 and _panel_edge(E, X, side, y, y + h):
                out.append({"where": "panel", "side": side, "x": int(X), "y0": int(y), "y1": int(y + h), "runs": r})
    return out


# ---------- 전체 ----------
LOGO_ZONE = (0.0, 0.82, 0.25, 1.0)  # 채널 로고 자리(왼쪽 아래) x0,y0,x1,y1 비율


def logo_contact(crops, win=20):
    """로고 자리 잘라낸 회색 영상 목록 → 샘플마다 '로고 바로 옆(1~4px)에 닿은, 로고 아닌 획' 비율.
    로고 = 앞뒤 win 샘플(±10초) 동안 밝기가 거의 안 변하고(표준편차<6) 가장자리가 있는 픽셀. 로고가 없으면 0.
    12-24 처럼 로고가 자막 첫 글자에 닿거나 덮으면 커진다."""
    A = np.stack(crops).astype(np.float32)
    out = []
    k = lambda r: np.ones((2 * r + 1, 2 * r + 1), np.uint8)
    for i in range(len(A)):
        seg = A[max(0, i - win):i + win + 1]
        med = np.median(seg, 0).astype(np.uint8)
        L = ((seg.std(0) < 6) & (cv2.dilate(cv2.Canny(med, 40, 120), k(1)) > 0)).astype(np.uint8)
        if L.sum() < 80:
            out.append(0.0)
            continue
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(L, k(3)), 8)
        j = 1 + int(np.argmax(st[1:, 4]))  # 가장 큰 고정 덩어리 = 로고
        Lm = (lab == j).astype(np.uint8)
        ring = (cv2.dilate(Lm, k(4)) > 0) & ~(cv2.dilate(Lm, k(1)) > 0)
        E = cv2.Canny(A[i].astype(np.uint8), 40, 120) > 0
        out.append(round(float((E & ring).sum() / max(1, ring.sum())), 4))
    return out


def scan(video, fps=2.0, t0=0.0, t1=0.0, raw_path=None):
    """샘플마다 검출기 원값 기록 [{t, ov, bd, cl, lg}]. raw_path 가 있으면 jsonl 로도 쓴다(문턱만 바꿔 다시 묶기용)."""
    raw, prev, crops = [], None, []
    x0, y0, x1, y1 = (int(v * s) for v, s in zip(LOGO_ZONE, (W, H, W, H)))
    for t, f in frames(video, fps, t0, t1):
        same = prev is not None and (cv2.absdiff(_small(prev), _small(f)) > 18).mean() < 0.0005  # 정지 장표: 앞 샘플 결과 재사용
        raw.append({"t": t, "ov": overlap_event(prev, f) if prev is not None and not same else None,
                    "bd": raw[-1]["bd"] if same else badges(f),
                    "cl": raw[-1]["cl"] if same else edge_clip(f),
                    "cam": raw[-1]["cam"] if same else bool(camera_scene(f))})
        crops.append(cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY))
        prev = f
    for r, v in zip(raw, logo_contact(crops) if crops else []):
        r["lg"] = v
    if raw_path:
        Path(raw_path).write_text("".join(json.dumps(r) + "\n" for r in raw), encoding="utf-8")
    return raw


def tab_rows(raw, near=6.0):
    """[(t, y, r)] 같은 반지름 원이 같은 줄에서 near*r 안에 붙어 나란한 곳 = 단계 탭·칩·체크박스 줄 (12-21-19 탭 '✓숙소' 칩 오탐 8).
    번호 배지는 카드마다 하나라 이웃 배지가 10r 이상 떨어진다(정답 5곳 10.1~27r)."""
    out = []
    for r in raw:
        for b in r["bd"]:
            if any(o is not b and abs(o["c"][2] - b["c"][2]) <= 2 and abs(o["c"][1] - b["c"][1]) <= 6
                   and abs(o["c"][0] - b["c"][0]) <= near * b["c"][2] for o in r["bd"]):
                out.append((r["t"], b["c"][1], b["c"][2]))
    return out


def _ov_ok(ov, min_score, min_spread, min_spread2, max_win, max_rin, max_band, max_fill, sub_swap=False):
    if not ov or ov["score"] < min_score or ov.get("spread", 99) < min_spread or ov.get("spread2", 99) < min_spread2:
        return False
    if ov.get("win", 0.0) >= max_win:  # 녹화 창 안쪽 변화(스크롤·페이지 전환) 제외: 9편 0.82~1.0, 진짜 가림 ≤0.59
        return False
    if max_rin is not None and ov.get("rin", 0.0) >= max_rin:  # (3차, 기본 꺼짐) 창 사각형 안에 다 듦. 여행쇼핑 형식은 장표 테두리 안 카드 가림도 0.96~0.98
        return False
    # (3차) 그대로 있는 띠 안 글자만 바뀜(바탕색 그대로): 띠 0.89~0.99·fill ≤5, 알약이 새로 덮음(12-21-21 18:23) fill 226
    if sub_swap and ov.get("band_c", 0.0) >= max_band and ov.get("fill_c", 999) <= max_fill:
        return False  # (3차, 기본 꺼짐) 폭이 바뀌는 자막 상자 교체. 12-21-21 12:26.5 자막이 각주 가림(맞음)도 같이 빠져서 기본은 끔
    return not (ov.get("band", 0.0) >= max_band and ov.get("fill", 999) <= max_fill)


def hits_of(raw, min_score=3, max_gap=2, min_spread=8, logo_thr=None, tab_window=10.0, min_spread2=5, max_win=0.8,
            max_rin=None, max_band=0.85, max_fill=10.0, sub_swap=False):
    hits = []
    tabs = tab_rows(raw)
    # 탭 줄은 샘플마다 원이 다 잡히지 않아(띄엄띄엄 2배 간격) 앞뒤 tab_window 초 안에 한 번이라도 탭으로 보인 줄이면 뺀다
    in_tab = lambda t, b: any(abs(tt - t) <= tab_window and abs(ty - b["c"][1]) <= 6 and abs(tr - b["c"][2]) <= 2 for tt, ty, tr in tabs)
    for r in raw:
        if logo_thr is not None and r.get("lg", 0) >= logo_thr:  # 기본 꺼짐: 12-23 배너가 로고를 덮는 것까지 잡혀 영상당 17개
            hits.append((r["t"], "logo", {"contact": r["lg"]}))
        # spread2: 두 프레임 모두에 있는 바깥 획만 센 퍼짐. 페이드 배너 0~1, 배너가 면책 문구를 덮고 걷힘(12-26 13:51) 5~6
        if _ov_ok(r["ov"], min_score, min_spread, min_spread2, max_win, max_rin, max_band, max_fill, sub_swap):
            hits.append((r["t"], "overlap", r["ov"]))
        # 아래 자막 띠(y>0.78H)의 원은 외곽선 자막 글자('ㅇ','0')가 대부분이라 뺀다 (12-26 실측 18개 중 14개)
        # 번호 배지는 단계 카드에 2개 이상 같은 크기로 줄(같은 y) 또는 열(같은 x)을 이룬다 → 짝 없는 원(이모지·글자)은 버림
        sib = lambda b: any(o is not b and abs(o["c"][2] - b["c"][2]) <= 2 and
                            (abs(o["c"][1] - b["c"][1]) <= 6 or abs(o["c"][0] - b["c"][0]) <= 6) for o in r["bd"])
        hits += [(r["t"], "badge", b) for b in r["bd"] if b["gap"] <= max_gap and b["c"][1] <= 0.78 * H and sib(b) and not in_tab(r["t"], b)]
        # 카메라 장면의 화면 끝 글자(책장 책등·판서 손글씨)는 연출이지 잘린 자막이 아니다 (12-21-07 7건, 12-25·26 판서 4건)
        if not r.get("cam"):
            hits += [(r["t"], "clip", c) for c in r["cl"]]
    return hits


def group(hits, fps, gap_s=3.0, min_len=2):
    """같은 종류 후보를 gap_s 안이면 한 구간으로. overlap 은 사건(전후 비교)이라 1샘플도 인정, 나머지는 min_len 샘플 이상."""
    segs = []
    for typ in ("overlap", "badge", "clip", "logo"):
        ts = sorted({t for t, k, _ in hits if k == typ})
        cur = None
        for t in ts:
            if cur and t - cur["t1"] <= gap_s:
                cur["t1"] = t
                cur["n"] += 1
            else:
                cur and segs.append(cur)
                cur = {"type": typ, "t0": t, "t1": t, "n": 1}
        cur and segs.append(cur)
    out = []
    for s in segs:
        if s["type"] != "overlap" and s["n"] < min_len:
            continue
        det = [(t, d) for t, k, d in hits if k == s["type"] and s["t0"] <= t <= s["t1"]]
        if s["type"] == "overlap":
            t_best, d_best = max(det, key=lambda x: x[1]["score"])
            s.update(score=d_best["score"], bbox=d_best["bbox"], at=t_best, kind=d_best["kind"])
        else:
            s.update(score=len(det), at=s["t0"])
        s["t1"] = round(s["t1"] + 1 / fps, 3)
        out.append(s)
    return sorted(out, key=lambda s: s["t0"])


def mmss(t):
    return "%d:%05.2f" % (int(t // 60), t % 60)


def _grab(video, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(max(0.0, t)), "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={W}:{H}", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    return cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR)


def save_frames(video, segs, d, fps=2.0):
    """후보마다 jpg. overlap 은 [앞 샘플 | 뒤 샘플] 두 장을 나란히(덮개가 어느 쪽에 있는지 보이게), 나머지는 한 장."""
    fd = d / "overlapqc_frames"
    fd.mkdir(exist_ok=True)
    for old in fd.glob("*.jpg"):
        old.unlink()
    for s in segs:
        t = s["at"]
        im = _grab(video, t)
        if im is None:
            continue
        if "bbox" in s:
            x0, y0, x1, y1 = s["bbox"]
            cv2.rectangle(im, (x0, y0), (x1, y1), (0, 0, 255), 2)
        cv2.putText(im, f"{s['type']} {mmss(t)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
        if s["type"] == "overlap":
            pv = _grab(video, t - 1 / fps)
            if pv is not None:
                cv2.putText(pv, f"before {mmss(t - 1 / fps)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
                im = np.hstack([pv, im])
        s["frame"] = f"{s['type']}_{t:07.2f}.jpg"
        (fd / s["frame"]).write_bytes(cv2.imencode(".jpg", im)[1].tobytes())  # cv2.imwrite 는 한글 경로에서 실패


def run(video, fps=2.0, t0=0.0, t1=0.0, with_frames=True, regroup=False, min_score=3, max_gap=2, min_len=2, min_spread=8, logo_thr=None, max_rin=None, sub_swap=False):
    d = WORK / Path(video).stem
    d.mkdir(parents=True, exist_ok=True)
    rp = d / "overlapqc_raw.jsonl"
    if regroup and rp.exists():
        raw = [json.loads(l) for l in rp.read_text(encoding="utf-8").splitlines() if l]
    else:
        raw = scan(video, fps, t0, t1, rp)
    segs = group(hits_of(raw, min_score, max_gap, min_spread, logo_thr, max_rin=max_rin, sub_swap=sub_swap), fps, min_len=min_len)
    if with_frames:
        save_frames(video, segs, d, fps)
    for s in segs:
        s["time"] = f"{mmss(s['t0'])}~{mmss(s['t1'])}"
    res = {"video": str(Path(video).resolve()), "fps": fps, "range": [t0, t1], "samples": len(raw),
           "settings": {"min_score": min_score, "min_spread": min_spread, "min_spread2": 5, "max_win": 0.8, "max_rin": max_rin, "max_band": 0.85, "max_fill": 10.0, "sub_swap": sub_swap, "logo_thr": logo_thr, "max_gap": max_gap, "min_len": min_len}, "candidates": segs,
           "count": {k: sum(s["type"] == k for s in segs) for k in ("overlap", "badge", "clip", "logo")}}
    (d / "overlapqc.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def diagnose(video, t, fps=2.0):
    fs = list(frames(video, fps, max(0.0, t - 1 / fps), t + 0.01))
    (tp, p), (tc, c) = fs[0], fs[-1]
    return {"t": tc, "overlap": overlap_event(p, c), "badge": badges(c), "clip": edge_clip(c)}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--fps", type=float, default=2.0)
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=0.0)
    ap.add_argument("--at", type=float, default=None)
    ap.add_argument("--no-frames", action="store_true")
    ap.add_argument("--regroup", action="store_true", help="overlapqc_raw.jsonl 을 다시 읽어 문턱만 바꿔 묶기")
    ap.add_argument("--min-score", type=int, default=3)
    ap.add_argument("--max-gap", type=int, default=2)
    ap.add_argument("--min-spread", type=int, default=8)
    ap.add_argument("--logo", type=float, default=None, help="로고-자막 접촉 후보 켜기(문턱, 예 0.06). 기본 꺼짐")
    ap.add_argument("--sub-swap", action="store_true", help="폭이 바뀌는 자막 상자 교체 제외(여행쇼핑 형식). 기본 꺼짐")
    ap.add_argument("--max-rin", type=float, default=None, help="창 사각형 안 변화 제외 켜기(예 0.95). AI윙스랩 녹화 창 형식용, 기본 꺼짐")
    a = ap.parse_args()
    if a.at is not None:
        print(json.dumps(diagnose(a.video, a.at, a.fps), ensure_ascii=False))
        sys.exit()
    r = run(a.video, a.fps, a.t0, a.t1, not a.no_frames, a.regroup, a.min_score, a.max_gap, min_spread=a.min_spread, logo_thr=a.logo, max_rin=a.max_rin, sub_swap=a.sub_swap)
    for s in r["candidates"]:
        print(s["type"], s["time"], "score", s["score"], s.get("frame", ""))
    print(r["count"])
