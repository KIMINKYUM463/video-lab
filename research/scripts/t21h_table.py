"""T0021 8차: 4-F 와 같은 지표표 (vlab 측정 결과만 읽음).
python research/scripts/t21h_table.py <이름> [<이름> ...]   (이름 = ../lab-work/ 폴더)
출력: markdown 표 + 정지≥8s run 목록(앞뒤 단어)
"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "analyze"))
from evidence import WORK, still_runs, words_near, mmss

rows, details = {}, []
for n in sys.argv[1:]:
    d = WORK / n
    csv = np.loadtxt(d / "frame_diff.csv", delimiter=",", skiprows=1)
    t, diff = csv[:, 1], csv[:, 2]
    dur_min = t[-1] / 60
    au = json.loads((d / "audio.json").read_text(encoding="utf-8"))
    fr = json.loads((d / "frames.json").read_text(encoding="utf-8"))
    ws = [w for s in json.loads((d / "words.json").read_text(encoding="utf-8"))["segments"] for w in s["words"]]
    runs = still_runs(t, diff)
    long8 = [r for r in runs if r[1] - r[0] >= 8]
    first10 = max([min(r[1], 10) - r[0] for r in runs if r[0] < 10] or [0])
    sil150 = sum(1 for s in au["silences"] if s["ms"] >= 150)
    full = sum(1 for c in fr["cuts"] if c["area"] >= 0.3)
    rows[n] = {
        "길이(분)": round(dur_min, 1),
        "정지 최장(s)": f"{runs[0][1] - runs[0][0]:.1f} ({mmss(runs[0][0])})",
        "정지≥8s 개수": len(long8),
        "그중 첫 120s": sum(1 for r in long8 if r[0] < 120),
        "첫 10초 정지 최장(s)": round(first10, 1),
        "무음≥150ms/분": round(sil150 / dur_min, 2),
        "급격한 소리 시작/분": f"{au['summary']['abrupt_start'] / dur_min:.2f} ({au['summary']['abrupt_start']})",
        "LUFS / TP / LRA": f"{au['integrated_lufs']}/{au['true_peak_dbtp']}/{au['lra_lu']}",
        "클리핑 표본": au.get("clipped_samples", "–"),
        "전면 컷/분": round(full / dur_min, 1),
    }
    for t0, t1 in long8:
        b, f = words_near(ws, t0, t1)
        details.append(f"- {n} {mmss(t0)}–{mmss(t1)} ({t1 - t0:.1f}s): …{b} | {f}…")
    for s in sorted(au["silences"], key=lambda s: -s["ms"])[:3]:
        b, f = words_near(ws, s["t0"], s["t1"])
        details.append(f"- {n} 무음 {mmss(s['t0'])} {s['ms']}ms: …{b} | {f}…")
    for x in [x for x in au["abrupt"] if x["kind"] == "abrupt_start"][:3]:
        details.append(f"- {n} 급상승 {mmss(x['t'])} {x['from_db']}→{x['to_db']} dB")

names = list(rows)
print("| 지표 | " + " | ".join(names) + " |\n|---|" + "---|" * len(names))
for k in rows[names[0]]:
    print(f"| {k} | " + " | ".join(str(rows[n][k]) for n in names) + " |")
print("\n" + "\n".join(details))
