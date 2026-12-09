"""captions.py 정답 검증. 실행: python tests/test_captions.py

1) explainer 정답 렌더: plans/sample.json 을 자막 있음/없음 두 번 렌더(../lab-work/T0006/, 없으면 npx remotion 으로 만듦).
   정답 bbox = 두 렌더의 픽셀 차이(상단 띠), 정답 등장/퇴장 프레임 = plan 장면 길이로 계산(Chrome.tsx TopCaption 규칙),
   정답 문구 = plan caption. 완료 조건: bbox ±4px, 등장 프레임 ±1.
2) 합성: 회색 영상 위 흰 글자+검은 외곽선(하단) → polarity=light 경로.
"""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "analyze"))
GT_DIR = LAB.parent / "lab-work" / "T0006"
EXP = LAB.parent / "explainer"
os.environ["VLAB_WORK"] = str(Path(tempfile.mkdtemp()) / "work")
import captions  # noqa: E402  (VLAB_WORK 를 먼저 정해야 결과가 임시 폴더로 간다)

FPS, W, H, BAND = 30, 1920, 1080, 200


def ensure_renders():
    plan = json.loads((EXP / "plans" / "sample.json").read_text(encoding="utf-8"))
    GT_DIR.mkdir(parents=True, exist_ok=True)
    nocap = {**plan, "scenes": [{k: v for k, v in s.items() if k != "caption"} for s in plan["scenes"]]}
    for name, p in (("cap", plan), ("nocap", nocap)):
        if not (GT_DIR / f"{name}.mp4").exists():
            pj = GT_DIR / f"sample_{name}.json"
            pj.write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
            subprocess.run(f'npx remotion render src/index.ts Explainer "{GT_DIR / (name + ".mp4")}" --props="{pj}" --log=error',
                           cwd=EXP, shell=True, check=True)
    return plan


def plan_truth(plan):
    """Explainer.tsx: 장면 프레임 = round(dur*30). TopCaption: 문자열 배열이면 i*len/n 반올림에서 교체."""
    out, at = [], 0
    for s in plan["scenes"]:
        n = round(s["dur"] * FPS)
        caps = s.get("caption")
        if caps:
            caps = caps if isinstance(caps, list) else [caps]
            st = [round(i * n / len(caps)) for i in range(len(caps))] + [n]
            for i, c in enumerate(caps):
                out.append({"f0": at + st[i], "f1": at + st[i + 1] - 1, "text": re.sub(r"\*\*|\{|\}", "", c)})
        at += n
    return out


def frames(p, h):
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"crop={W}:{h}:0:0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    while len(b := pr.stdout.read(W * h * 3)) == W * h * 3:
        yield np.frombuffer(b, np.uint8).reshape(h, W, 3)


def diff_bbox(truth):
    """구간마다 페이드(첫 3프레임) 이후 프레임 차이 bbox 의 중앙값."""
    per = {}
    for k, (a, b) in enumerate(zip(frames(GT_DIR / "cap.mp4", BAND), frames(GT_DIR / "nocap.mp4", BAND))):
        ys, xs = np.where(np.abs(a.astype(int) - b.astype(int)).max(2) > 40)
        if len(ys):
            per[k] = (xs.min(), ys.min(), xs.max(), ys.max())
    return [np.median([per[k] for k in range(t["f0"] + 3, t["f1"] + 1) if k in per], 0) for t in truth]


def cer(a, b):
    a, b = re.sub(r"\s|\|", "", a or ""), re.sub(r"\s", "", b)
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1] / max(1, len(b))


def test_explainer():
    truth = plan_truth(ensure_renders())
    gt_bb = diff_bbox(truth)
    segs = captions.run(GT_DIR / "cap.mp4", band=(0, 0.15))["segments"]
    assert len(segs) == len(truth), (len(segs), len(truth))
    worst_f, worst_px, cers = 0, 0, []
    for s, t, g in zip(segs, truth, gt_bb):
        worst_f = max(worst_f, abs(s["f0"] - t["f0"]), abs(s["f1"] - t["f1"]))
        worst_px = max(worst_px, float(np.abs(np.array(s["bbox"]) - g).max()))
        cers.append(cer(s.get("text"), t["text"]))
    print(f"explainer: 구간 {len(segs)}/{len(truth)}, 등장·퇴장 최대 오차 {worst_f}프레임, bbox 최대 오차 {worst_px:.1f}px, "
          f"OCR 문자오류율 평균 {np.mean(cers):.3f} 최대 {max(cers):.3f}")
    assert worst_f <= 1 and worst_px <= 4
    assert np.mean(cers) <= 0.05, cers  # 문구는 보조 정보: 평균만 강제
    return {"segments": len(segs), "frame_err_max": worst_f, "bbox_err_max_px": worst_px,
            "ocr_cer_mean": round(float(np.mean(cers)), 4), "ocr_cer_max": round(max(cers), 4)}


def test_light_synthetic():
    tmp = Path(tempfile.mkdtemp())
    w, h, fps = 1280, 720, 30
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 44)
    txt = "흰 글자 외곽선 자막"
    for i in range(3 * fps):
        im = Image.new("RGB", (w, h), (90, 100, 110))
        ImageDraw.Draw(im).rectangle([0, 0, w, 300], fill=(30, 140, 60))
        if 30 <= i < 75:
            ImageDraw.Draw(im).text((w // 2, 650), txt, font=font, fill=(255, 255, 255), anchor="ms", stroke_width=3, stroke_fill=(0, 0, 0))
        im.save(tmp / f"{i:04d}.png")
    v = tmp / "light.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", str(tmp / "%04d.png"), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "18", str(v)], check=True)
    ref = Image.new("L", (w, h), 0)
    ImageDraw.Draw(ref).text((w // 2, 650), txt, font=font, fill=255, anchor="ms")  # 정답 = 흰 채움 (외곽선 제외)
    ys, xs = np.where(np.array(ref) >= 128)
    segs = captions.run(v, band=(0.75, 1.0), do_ocr=False)["segments"]
    assert len(segs) == 1, segs
    s = segs[0]
    err = np.abs(np.array(s["bbox"]) - [xs.min(), ys.min(), xs.max(), ys.max()]).max()
    print(f"light 합성: f0 {s['f0']} f1 {s['f1']} (정답 30·74), bbox 오차 {err}px, 색 {s['colors'][:1]}")
    assert abs(s["f0"] - 30) <= 1 and abs(s["f1"] - 74) <= 1 and err <= 4
    assert s["colors"][0][0] in ("#FFFFFF", "#FEFEFE", "#FDFDFD", "#FCFCFC") or int(s["colors"][0][0][1:3], 16) >= 235


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test_light_synthetic()
    if not (EXP / "plans" / "sample.json").exists():  # 다른 PC 새 clone 에는 explainer 프로젝트가 없다: 합성 테스트만 돌린다
        print("captions ok (synthetic only; explainer 없음 → 렌더 비교 건너뜀)")
        sys.exit(0)
    r = test_explainer()
    print("captions ok", json.dumps(r, ensure_ascii=False))
