"""P3~P12 정지>=8s 전 구간: 중간 프레임 + 앞뒤 단어 + 구간 안 단어 수 -> lab-work/t21g/"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
LAB = Path(r"C:/Users/김인겸/Desktop/shorts-templates/lab")
sys.path.insert(0, str(LAB / "analyze"))
from evidence import still_runs, words_near, mmss
WORK = LAB.parent / "lab-work"; OUT = WORK / "t21g"; OUT.mkdir(exist_ok=True)
SRC = Path.home() / "Downloads/AI윙스랩_새소재편집"
rows = []
for v in [f"P{i}" for i in range(3, 13)]:
    d = WORK / f"인터뷰짬뽕_{v}"
    c = np.loadtxt(d / "frame_diff.csv", delimiter=",", skiprows=1)
    ws = json.loads((d / "words.json").read_text(encoding="utf-8"))
    ws = [w for s in ws["segments"] for w in s["words"]]
    for t0, t1 in still_runs(c[:, 1], c[:, 2]):
        if t1 - t0 < 8: break
        b, a = words_near(ws, t0, t1)
        nw = sum(1 for w in ws if t0 <= w["t0"] < t1)
        tag = f"{v}_{int(t0)}"
        for k, tt in (("a", t0 + 1), ("m", (t0 + t1) / 2), ("z", t1 - 1)):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.2f}", "-i", str(SRC / v / f"인터뷰짬뽕_{v}.mp4"),
                            "-frames:v", "1", "-vf", "scale=480:-2", str(OUT / f"{tag}_{k}.jpg")], check=True)
        rows.append(dict(v=v, t0=round(t0, 1), at=mmss(t0), dur=round(t1 - t0, 1), words_in=nw, before=b, after=a, tag=tag))
(OUT / "stills.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
for r in rows: print(r["tag"], r["at"], r["dur"], r["words_in"], "|", r["before"], "/", r["after"])
print(len(rows))
