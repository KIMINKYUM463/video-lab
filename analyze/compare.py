"""여러 영상의 vlab 측정 결과를 같은 지표로 나란히 비교한다.

python analyze/compare.py <이름1> <이름2> ...   (이름 = ../lab-work/ 아래 폴더명)
→ 표를 출력하고 ../lab-work/compare_<날짜>.md 로 저장

지표는 모두 측정값이다. 해석(좋다/나쁘다)은 넣지 않는다.
- 발화 쉼: 연속 단어 사이 간격(whisper 단어 타임스탬프 기준, ±50~150ms 오차 가능) 중 문장 끝(. ? !)과 문장 안을 나눠 본다.
- 무음: 10ms RMS가 말소리 레벨-35dB 아래로 150ms 이상 (BGM이 깔리면 덜 잡힌다 → bgm 의심 열 참고).
- 화면: 한 프레임 하드 변화(컷·자막 교체 등) 간격, 정지 프레임 비율, 변화 없는 최장 구간.
"""
import json, sys, datetime as dt
from pathlib import Path
import numpy as np

WORK = Path(__file__).resolve().parents[2] / "lab-work"


def pct(a, q):
    return round(float(np.percentile(a, q)), 3) if len(a) else None


def metrics(name):
    d = WORK / name
    pr = json.loads((d / "probe.json").read_text(encoding="utf-8"))
    fr = json.loads((d / "frames.json").read_text(encoding="utf-8"))
    au = json.loads((d / "audio.json").read_text(encoding="utf-8"))
    wd = json.loads((d / "words.json").read_text(encoding="utf-8"))
    dur = pr["duration_s"]
    mins = dur / 60
    ws = [w for s in wd["segments"] for w in s["words"]]
    gaps_end, gaps_in = [], []
    for a, b in zip(ws, ws[1:]):
        g = b["t0"] - a["t1"]
        if g < 0 or g > 5:
            continue
        (gaps_end if a["w"].endswith((".", "?", "!")) else gaps_in).append(g)
    syl = sum(len([c for c in w["w"] if "가" <= c <= "힣"]) for w in ws)
    speech_time = sum(w["t1"] - w["t0"] for w in ws)
    diff = np.loadtxt(d / "frame_diff.csv", delimiter=",", skiprows=1)[:, 2]
    moving = diff >= 0.5
    # 변화 없는 최장 구간 (diff<0.5 연속)
    longest, run = 0, 0
    for m in moving:
        run = 0 if m else run + 1
        longest = max(longest, run)
    cuts = [c["t"] for c in fr["cuts"]]
    full = [c["t"] for c in fr["cuts"] if c["area"] >= 0.3]
    iv = np.diff([0] + cuts + [dur])
    sp = d / "subs.json"
    sj = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {"summary": {}, "segments": []}
    su, segs = sj["summary"], sj["segments"]
    # 컷이 자막 한 덩어리 안쪽(양끝 0.2s 여유 = 샘플링 오차 1/6s 보다 큼)에서 일어남 = 같은 자막이 컷을 넘어 유지
    full_in_sub = sum(any(s["t0"] + 0.2 < t < s["t1"] - 0.2 for s in segs) for t in full)
    return {
        "영상": name, "길이(분)": round(mins, 1),
        "단어/분": round(len(ws) / mins, 1), "음절/초(발화 중)": round(syl / speech_time, 2) if speech_time else None,
        "문장끝 쉼 중앙(s)": pct(gaps_end, 50), "문장끝 쉼 p90(s)": pct(gaps_end, 90),
        "문장안 쉼 중앙(s)": pct(gaps_in, 50), "쉼≥0.3s/분": round(sum(g >= 0.3 for g in gaps_end + gaps_in) / mins, 1),
        "무음≥150ms/분": round(au["summary"]["silence_count"] / mins, 2),
        "LUFS": au["integrated_lufs"], "TP(dBTP)": au["true_peak_dbtp"], "LRA": au["lra_lu"],
        "하드변화/분": round(len(cuts) / mins, 1), "하드변화 간격 중앙(s)": pct(iv, 50), "간격 p90(s)": pct(iv, 90),
        "움직임 프레임 비율": round(float(moving.mean()), 3), "정지 최장(s)": round(longest / pr["fps"], 1),
        "움직임 구간/분": round(len(fr["motion_runs"]) / mins, 1),
        # onset/분은 뺐다: 실사 발화는 파열음마다 onset이 잡혀 효과음 지표로 못 쓴다 (실측 74~110/분)
        "전면 컷/분(면적≥0.3)": round(len(full) / mins, 1),
        "전면 컷 중 발화 도중 비율": round(sum(any(w["t0"] + 0.03 < t < w["t1"] - 0.03 for w in ws) for t in full) / len(full), 2) if full else None,
        # 자막(subs.py, 흰 글자만): subs.json 없으면 None
        "자막 노출 비율": su.get("coverage_ratio"),
        "자막 구간/분": round(su["segments"] / mins, 1) if su else None,
        "자막 노출 중앙(s)": su["dur_s_p10_50_90"][1] if su else None,
        "자막 글자높이/화면높이": su.get("line_h_ratio_median"),
        "자막 1줄 비율": su["lines_share"].get("1") if su else None,
        "자막 아래여백/화면": su["bottom_margin_ratio_p10_50_90"][1] if su else None,
        "전면 컷 중 자막 유지 비율": round(full_in_sub / len(full), 2) if su and full else None,
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [metrics(n) for n in sys.argv[1:]]
    keys = list(rows[0])
    lines = ["| 지표 | " + " | ".join(r["영상"] for r in rows) + " |", "|---|" + "---|" * len(rows)]
    lines += [f"| {k} | " + " | ".join(str(r[k]) for r in rows) + " |" for k in keys[1:]]
    out = "\n".join(lines)
    print(out)
    (WORK / f"compare_{dt.date.today()}.md").write_text(out + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
