"""화면 녹화 속 글자 사각형을 시각별로 뽑아 props.json 에 textRects 로 넣는다 (Guide.tsx callout·typed 가 피할 대상).

python analyze/add_textrects.py <props.json> <public 폴더> [--step 0.5] [--keep x,y,w,h ...] [--out 새props.json]
--keep: 글자는 아니지만 덮으면 안 되는 고정 영역(원본 녹화 안의 카메라 PIP 등, 원본 px). 모든 시각에 더한다
→ props["textRects"] = [{"t": 합성 시각(초), "r": [[x,y,w,h], ...] (원본 녹화 px)}, ...]  사각형이 바뀐 시각만 남김

방법: lab/analyze/captions.py 의 glyph_mask(blackhat+tophat, 21px 구조 요소: 획보다 넓은 면은 지워지고 획만 남음)를
밝은 글자·어두운 글자 두 번 돌려 합치고, 가로로 붙여(25x9 팽창) 단어·줄 단위 사각형으로 묶는다.
captions.py 와 다른 점: 카드 테두리처럼 속이 빈 큰 사각형(채움 8% 미만, 한 변 80px 초과)은 글자가 아니므로 뺀다.
한계: 아이콘·그림 일부도 글자로 잡힌다(피할 대상이 늘 뿐 덮는 일은 없음). 0.5초 사이에 바뀐 글자는 다음 표본까지 모른다.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2

K = cv2.getStructuringElement(cv2.MORPH_RECT, (21, 21))
JOIN = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 9))  # 글자 사이(~10px)·받침은 잇고, 줄 사이(≥14px)는 안 잇는다


def strokes(y, thr=25):  # 25: 흰 바탕 연회색 칩 글자(실제 녹화 93초 "호들갑 리뷰어")를 40 에서는 놓쳤다
    """밝은 배경 위 어두운 획 + 어두운 배경 위 밝은 획. 속 빈 테두리·화면 절반 넘는 선은 뺀다."""
    out = np.zeros(y.shape, bool)
    H, W = y.shape
    for op in (cv2.MORPH_BLACKHAT, cv2.MORPH_TOPHAT):
        m = (cv2.morphologyEx(y, op, K) >= thr).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
        keep = np.zeros(n, bool)
        for i in range(1, n):
            w, h, a = st[i, 2], st[i, 3], st[i, 4]
            hollow = max(w, h) > 80 and a / (w * h) < 0.08
            keep[i] = a >= 4 and w <= W * 0.5 and h <= H * 0.5 and not hollow
        out |= keep[lab]
    return out


def rects(rgb):
    y = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    m = cv2.dilate(strokes(y).astype(np.uint8), JOIN)
    n, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
    # 팽창으로 커진 만큼(가로 12, 세로 4) 되돌린다
    return [[int(x + 12), int(yy + 4), int(w - 24), int(h - 8)] for x, yy, w, h, a in st[1:] if w - 24 >= 8 and 6 <= h - 8 <= 200]


def frames(path, ss, dur, step, W, H):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(dur), "-i", str(path), "-vf", f"fps=1/{step},scale={W}:{H}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("props"); ap.add_argument("public"); ap.add_argument("--step", type=float, default=0.5); ap.add_argument("--out")
    ap.add_argument("--keep", nargs="*", default=[])
    a = ap.parse_args()
    props = json.loads(Path(a.props).read_text(encoding="utf-8"))
    W, H = props["width"], props["height"]
    keep = [[int(v) for v in k.split(",")] for k in a.keep]
    out, last = [], None
    for c in props["clips"]:
        src = Path(a.public) / c["src"]
        if not src.exists():
            sys.exit(f"없는 클립: {src}")
        for i, rgb in enumerate(frames(src, c["srcStart"], c["dur"], a.step, W, H)):
            r = rects(rgb) + keep
            if r != last:
                out.append({"t": round(c["start"] + i * a.step, 3), "r": r})
                last = r
    props["textRects"] = out
    Path(a.out or a.props).write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    print(f"textRects {len(out)}개 시각, 사각형 평균 {np.mean([len(x['r']) for x in out]) if out else 0:.1f}개")


if __name__ == "__main__":
    main()
