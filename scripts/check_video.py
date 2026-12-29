"""편집 끝난 영상 한 편을 검수하고 음량·클리핑을 고친 사본을 만든다. 원본은 절대 바꾸지 않는다.

python scripts/check_video.py <완성영상.mp4> [--preset deliver-remotion-14|mixed-loudness-16] [--words] [--out 폴더] [--build 구간폴더 ...]

결과 (기본: 영상과 같은 폴더)
  <이름>_검수.md         문제 목록(시각 mm:ss, 근거 수치)과 판정
  <이름>_mastered.mp4    음량이 목표 밖이거나 피크·클리핑이 있을 때만 만든다 (영상은 재인코딩 없이 복사)
--words : 음성 인식으로 문제 지점의 말을 같이 적는다 (첫 실행 때 모델 약 3GB 내려받음, GPU 없으면 느림)
--build : 편집 build 구간 폴더(props.json·audio.json 이 든 곳)를 영상에 나오는 순서로. 예: --build work/build/hook work/build/intro work/build/outro
          주면 (1) 소리 급시작을 편집점과 소재 안 소리 시작으로 나누고 (2) 효과 문구가 말을 잘라 쓴 것인지 보고
          (3) 단어 시각(--words, 또는 이 영상으로 이미 잰 words.json)이 있으면 효과 시각과 실제 말 시작을 비교하고
          (4) 끼워 넣은 카드 때문에 한 말이 둘로 갈라진 곳을 찾는다. 원본 소리(build 옆 public/)가 있으면 그것으로, 없으면 완성 영상 소리로 본다.
          --build 없이 완성 영상만으로는 (4)를 못 찾는다(7편 6곳 중 0~3곳, 다른 편은 후보가 분당 최대 8건).
테스트: python tests/test_check_build.py · tests/test_flash.py · tests/test_short_shot.py · tests/test_zoom_jump.py
검사 항목: 소리 급단절(말끝 잘림 후보) · 1프레임 튐 · 클리핑 · True Peak · 통합 음량 · 1.2초 넘는 무음 · 8초 넘게 멈춘 화면 · 검은 프레임 · 0.4초 안 되는 샷
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LAB / "analyze"), str(LAB / "engine"), str(LAB / "scripts"), str(LAB / "tests")]
import numpy as np
import vlab, loudness
from evidence import still_runs, mmss
from check_flash import flashes
from plan_effects import load_audio, speech_start

STILL_MAX_S = 8.0  # 레퍼런스 인터뷰 본문 정지 최장 3.1~5.5s (research/findings/2026-12-04_own-channel-diagnosis.md)
# 100만+ 인터뷰 5채널(T0017) 전면 컷 사이 샷 최단 15프레임(0.5s, 흰 번쩍임 추정 2프레임 1건 제외) → 0.4s(30fps 12프레임) 미만은 튐.
MIN_SHOT_S, FULL_CUT_AREA = 0.4, 0.3  # 면적 0.3 미만 변화(자막·그래픽 교체)는 샷 경계가 아니다


def short_shots(cuts, fps, min_s=MIN_SHOT_S):
    """frames.json cuts → [(시작 t, 프레임 수)] 전면 컷 두 개 사이가 min_s 보다 짧은 샷."""
    c = [x for x in cuts if x["area"] >= FULL_CUT_AREA]
    n = round(min_s * fps)
    return [(a["t"], b["frame"] - a["frame"]) for a, b in zip(c, c[1:]) if b["frame"] - a["frame"] < n]


JUMP_AREA = 0.08  # 7편 QC(T0076): 같은 구도 안 원본 점프 컷은 면적 0.10~0.17, 자막 교체는 0.05 안팎


def zoom_jumps(cuts, fps, min_s=MIN_SHOT_S):
    """전면 컷 뒤 min_s 안에 같은 구도 점프 컷(면적 JUMP_AREA~FULL_CUT_AREA)이 오면 [(전면 컷 t, 프레임 수)].
    shortcut: 완성 영상만 보므로 카드가 걷히는 순간도 걸린다(확인 권장으로만 냄), 원본 클립을 알면 원본 프레임 차이로 바꾼다."""
    out = []
    for i, a in enumerate(cuts):
        if a["area"] < FULL_CUT_AREA:
            continue
        nxt = next((b for b in cuts[i + 1:] if b["frame"] > a["frame"]), None)
        if nxt and JUMP_AREA <= nxt["area"] < FULL_CUT_AREA and nxt["frame"] - a["frame"] < round(min_s * fps):
            out.append((a["t"], nxt["frame"] - a["frame"]))
    return out


EDGE_S = 0.03       # 급시작이 클립 시작·끝에서 이 안이면 편집점 (T0054)
SYNC_TOL_S = 0.25   # 효과 시각과 말 시작의 허용 차이. 7편에서 맞는 효과는 0.15초 이하, 확인된 이른 효과는 0.40초 이상


def load_build(dirs):
    """구간 폴더들 → [{"t0": 영상에서 시작 시각, "dur", "props", "audio"}]. 순서 = 영상에 이어 붙인 순서."""
    out, t = [], 0.0
    for d in map(Path, dirs):
        p, a = (json.loads((d / n).read_text(encoding="utf-8")) for n in ("props.json", "audio.json"))
        dur = p["durationInFrames"] / p["fps"]
        out.append({"dir": d, "t0": t, "dur": dur, "props": p, "audio": a})
        t += dur
    return out


def split_starts(issues, build):
    """cutqc 문제 목록 → (문제, 참고). 급시작이 소리 클립 경계가 아니면 편집이 만든 것이 아니라 소재 안 소리 시작이라 참고로 뺀다."""
    edges = [s["t0"] + t for s in build for c in s["audio"]["clips"] for t in (c["start"], c["start"] + c["dur"])]
    bad, info = [], []
    for i in issues:
        if i["type"] != "abrupt_start":
            bad.append(i)
        elif any(abs(i["t"] - e) <= EDGE_S + 1e-6 for e in edges):
            bad.append({**i, "type": "edit_start"})
        else:
            info.append({**i, "type": "source_start"})
    return bad, info


def norm(s):
    """비교용 글자: 띄어쓰기·문장부호·이모지를 빼고 1,000만 = 천만 으로 맞춘다."""
    s = re.sub(r"[^\w%]", "", s.replace("~", "").lower())
    return re.sub(r"(?<!\d)1(000|00)만", lambda m: {"000": "천만", "00": "백만"}[m.group(1)], s)


def timed_texts(e):
    """말에 맞춰 켜지는 글 [(글, 시각)]: 체크·단계·칩·쌓기·시간 항목, 표의 줄, 비교 승자, 거대 글씨."""
    out = [(i["text"], i["t"]) for k in ("items", "steps") for i in e.get(k, []) if "t" in i]
    out += [(" ".join(r["cells"]), r["t"]) for r in e.get("rows", []) if "t" in r]
    out += [(e[e["winner"]]["value"], e["tw"])] if "tw" in e else []
    return out + ([(e["text"], e["t0"])] if e["type"] == "bigtype" else [])


def spoken_texts(e):
    """말을 잘라 써야 하는 글 [(글, 시각)]. 질문·챕터·이름·카드 제목(이름표)은 말이 아니라 뺀다."""
    out = [(i["text"], i.get("t", e["t0"])) for k in ("items", "steps") for i in e.get(k, [])]
    out += [(c, r.get("t", e["t0"])) for r in e.get("rows", []) for c in r["cells"][1:]]
    out += [(e[k]["value"], e["t0"]) for k in ("left", "right") if e["type"] == "compare"]
    if e["type"] in ("title", "titlecard", "bigtype", "xmark", "aside", "emoji"):
        out.append((e.get("text"), e["t0"]))
    if e["type"] == "title":
        out.append((e.get("sub"), e["t0"]))
    return [(x, t) for x, t in out if x and norm(x)]


def rephrased(build, words=()):
    """효과 문구가 그 구간 자막이나 인식된 말의 연속 구간에 없으면 [(영상 시각, 글)]."""
    out = []
    for s in build:
        said = [norm("".join(x["text"] for x in s["props"]["subs"])),
                norm("".join(w["w"] for w in words if s["t0"] <= w["t0"] < s["t0"] + s["dur"]))]
        out += [(s["t0"] + t, x) for e in s["props"]["events"] for x, t in spoken_texts(e) if not any(norm(x) in y for y in said)]
    return out


def late_effects(build, words, audio, sr):
    """효과 글의 첫 단어를 2초 안 인식 단어에서 찾아(없으면 효과 시각에 시작하는 단어) 실제 말 시작(plan_effects.speech_start)과 비교
    → (어긋난 [(영상 시각, 글, 차이)], 비교한 수, 전체 수).
    shortcut: 첫 단어가 말과 다르고 효과 시각이 단어 시작도 아니면 비교하지 못한다(비교한 수로 드러냄), 그런 글이 많아지면 문구 정렬을 넣는다."""
    start = lambda w: speech_start(audio, sr, w["t0"], w["t1"], w["t1"] + 0.5)
    bad, n, total = [], 0, 0
    for s in build:
        for e in s["props"]["events"]:
            for text, t in timed_texts(e):
                total += 1
                t += s["t0"]
                head = next((x for x in map(norm, text.split()) if x), "")
                near = [(w, p) for p, w in zip([None, *words], words) if abs(w["t0"] - t) < 2 and (x := norm(w["w"])) and
                        (x == head or min(len(x), len(head)) >= 2 and x[:2] == head[:2])]
                near = near or [(w, None) for w in words if abs(w["t0"] - t) <= 0.1]  # 같은 소리를 다시 인식해도 95% 는 0.1초 안
                if not near:
                    continue
                n += 1
                w, prev = min(near, key=lambda c: abs(c[0]["t0"] - t))
                ons = [start(w)] + ([start(prev)] if prev and norm(prev["w"]) in ("이", "그", "저") else [])  # '이 영상을' 의 '이' 에 맞춰도 맞다
                dt = min((t - o for o in ons), key=abs)
                if abs(dt) > SYNC_TOL_S + 1e-6:
                    bad.append((t, text, dt))
    return bad, n, total


def level(x, sr):
    """10ms 마다의 소리 크기(dB, 50ms 평균)와 큰 말소리 기준(10ms 크기의 상위 10%)."""
    h = sr // 100
    p = (x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1) + 1e-12
    return 10 * np.log10(np.convolve(p, np.ones(5) / 5, "same")), 10 * np.log10(np.percentile(p, 90))


def split_words(build, mix, sr):
    """끼워 넣은 카드에 갈린 말 → (문제 [(자른 영상 시각, 나머지가 나오는 시각, 조용해지기까지 초)], 본 곳 수, 원본 소리로 본 수).
    원본은 이어지는데(0.05초 안) 출력에서 떨어진 두 클립 = 사이에 무언가를 넣은 컷. 자른 자리 가까이에 조용한 때가 없으면 말 중간이다.
    단어 인식 시각으로 자르면 앞말 끝이 0.4초쯤 남는다(7편 6곳). 컷에 페이드가 있고 끝말이 작아 급단절 검사에는 안 걸린다.
    shortcut: 문턱은 7편과 다른 편집 34곳으로 맞췄다, 배경 소음이 큰 원본에서 틀리면 말소리 검출(VAD)로 바꾼다."""
    mlv, mtop = level(mix, sr)
    cache, bad, n, by_src = {}, [], 0, 0
    for s in build:
        clips = sorted(s["audio"]["clips"], key=lambda c: c["start"])
        for i, a in enumerate(clips):
            end, x = a["start"] + a["dur"], a["srcStart"] + a["dur"]
            b = next((b for b in clips[i + 1:] if b["src"] == a["src"] and abs(b["srcStart"] - x) <= 0.05), None)
            if b is None or b["start"] - end <= 0.1:
                continue
            n += 1
            cut, back = s["t0"] + end, s["t0"] + b["start"]
            if a["src"] not in cache:
                try:
                    cache[a["src"]] = level(*load_audio(s["dir"].parents[1] / "public" / a["src"]))
                except (subprocess.CalledProcessError, ValueError, IndexError):  # 파일이 없거나 소리 없는 화면용 사본
                    cache[a["src"]] = None
            if cache[a["src"]]:
                lv, top = cache[a["src"]]
                at, quiet, tol = round(x * 100), max(np.percentile(lv, 5) + 10, top - 28), 0.06
                by_src += 1
            else:  # 완성 영상: 자르기 전과 카드 뒤를 이어 붙이면 원본 소리가 된다. 배경음이 있어 문턱을 높인다
                lv = np.r_[mlv[max(0, round(cut * 100) - 100):round(cut * 100)], mlv[round(back * 100):round(back * 100) + 100]]
                at, quiet, tol = min(100, round(cut * 100)), mtop - 22, 0.05
            q = np.flatnonzero(lv < quiet)
            if not len(q) or abs(q - at).min() / 100 >= tol - 1e-6:
                calm = next((i for i in range(at, min(at + 100, len(lv) - 5)) if (lv[i:i + 5] < quiet).all()), None)  # 받침 사이 짧은 틈(0.02초)은 건너뛴다
                bad.append((cut, back, None if calm is None else (calm - at) / 100))
    return bad, n, by_src


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--preset", default="deliver-remotion-14")
    ap.add_argument("--words", action="store_true"); ap.add_argument("--out")
    ap.add_argument("--build", nargs="+", metavar="구간폴더", help="편집 build 구간 폴더(영상 순서대로)")
    a = ap.parse_args()
    src = Path(a.video).resolve()
    if not src.exists():
        sys.exit(f"영상이 없습니다: {src}")
    out = Path(a.out).resolve() if a.out else src.parent
    out.mkdir(parents=True, exist_ok=True)
    preset = json.loads((LAB / f"presets/audio/{a.preset}.json").read_text(encoding="utf-8-sig"))
    t = preset["targets"]

    build = load_build(a.build) if a.build else []
    if build and abs((bl := build[-1]["t0"] + build[-1]["dur"]) - vlab.probe(src)["duration_s"]) > 0.2:
        sys.exit(f"--build 구간 길이 합 {bl:.2f}초가 영상 길이와 다릅니다. 이 영상을 만든 build 폴더를 영상 순서대로 주세요.")

    print("1/4 화면 전체 프레임 측정…"); meta = vlab.probe(src); vlab.frames(src, sheets=0); flash = flashes(src)
    print("2/4 소리 측정…"); au = vlab.audio(src)
    if a.words:
        print("   음성 인식…"); vlab.words(src)
    issues = vlab.cutqc(src)
    d = vlab.out_dir(src)
    info, notes, off, split, cut_off = [], [], [], [], []
    if build:
        issues, info = split_starts(issues, build)
        wp = d / "words.json"
        ws = [w for s in vlab.load(d, "words.json")["segments"] for w in s["words"]] if wp.exists() and wp.stat().st_mtime > src.stat().st_mtime else []
        info += [{"t": tt, "type": "rephrased", "severity": "low", "evidence": f"'{x}': 자막·말에 그대로 없음"} for tt, x in rephrased(build, ws)]
        mix = load_audio(src)
        split, n, by_src = split_words(build, *mix)
        cut_off = [x for x in split if x[2] is None or x[2] >= 0.3]  # 확인된 6곳은 0.38초 이상 남았다. 그보다 짧으면 꼬리만 잘린 것이라 확인 권장
        notes.append(f"- 카드에 갈린 말: 끼워 넣은 컷 {n}곳 중 {len(split)}곳 (원본 소리로 {by_src}곳, 완성 영상 소리로 {n - by_src}곳 확인)")
        if ws:
            off, n, total = late_effects(build, ws, *mix)
            notes.append(f"- 효과 시각: 글 {total}개 중 {n}개를 말 시작과 비교, {len(off)}개가 {SYNC_TOL_S}초 넘게 어긋남 (나머지는 첫 단어를 말에서 못 찾음)")
        else:
            notes.append("- 효과 시각: 비교 안 함 (이 영상의 단어 시각 없음, --words 를 붙이면 비교)")
    else:
        notes.append("- 카드에 갈린 말·효과 시각·문구: 확인 안 함 (--build 를 주면 확인)")
    csv = np.loadtxt(d / "frame_diff.csv", delimiter=",", skiprows=1)
    stills = [(s, e) for s, e in still_runs(csv[:, 1], csv[:, 2]) if e - s >= STILL_MAX_S]
    cuts = vlab.load(d, "frames.json")["cuts"]
    shorts, jumps = short_shots(cuts, meta["fps"]), zoom_jumps(cuts, meta["fps"])

    print("3/4 음량 판정…")
    lufs, tp = au["integrated_lufs"], au["true_peak_dbtp"]
    need_master = (abs(lufs - t["integrated_lufs"]) > t["tolerance_lu"] or tp > t["true_peak_max_dbtp"] or au["clipped_samples"] > 0)
    mastered = None
    if need_master:
        print("4/4 음량·피크 보정 사본 만드는 중…")
        mastered = out / f"{src.stem}_mastered.mp4"
        r = loudness.fix(src, mastered, preset)
    else:
        print("4/4 음량은 목표 안 — 보정 사본 만들지 않음"); r = None

    high = [i for i in issues if i["severity"] == "high"]
    verdict = "수정 필요" if high or stills or shorts or cut_off else ("확인 권장" if issues or jumps or flash or off or split else "통과")
    L = [f"# 검수 — {src.name}", "",
         f"- 판정: **{verdict}**  (자동 측정 결과. 지적된 곳은 해당 시각을 직접 보고 듣고 확정할 것)",
         f"- 길이 {mmss(meta['duration_s'])} · {meta['width']}x{meta['height']} · {meta['fps']}fps",
         f"- 음량 {lufs} LUFS · True Peak {tp} dBTP · 클리핑 {au['clipped_samples']} 표본 (목표 {t['integrated_lufs']}±{t['tolerance_lu']} LUFS, TP ≤ {t['true_peak_max_dbtp']})",
         f"- 보정 사본: " + (f"`{mastered.name}` → {r['integrated_lufs']} LUFS · TP {r['true_peak_dbtp']} dBTP · "
                           f"{'목표 맞춤' if r['ok'] else '목표 못 맞춤 — 원본 소리 확인 필요'}" if r else "만들지 않음 (원본 그대로 사용 가능)"),
         *notes, "", "## 문제 목록", ""]
    rows = [(i["t"], i["type"], i["severity"], i["evidence"], i.get("words", "")) for i in issues]
    rows += [(s, "long_still_screen", "high", f"화면이 {e - s:.1f}초 동안 멈춤 (기준 {STILL_MAX_S:.0f}초)", "") for s, e in stills[:15]]
    rows += [(t0, "short_shot", "high", f"샷이 {n}프레임({n / meta['fps']:.2f}초)뿐 (기준 {MIN_SHOT_S}초)", "") for t0, n in shorts]
    rows += [(t0, "zoom_then_jump", "medium", f"확대 컷 {n}프레임({n / meta['fps']:.2f}초) 뒤 같은 구도 점프 컷 (사실상 짧은 샷, 카드 걷힘이면 무시)", "") for t0, n in jumps]
    rows += [(f / meta["fps"], "flash_frame", "medium", f"{f}프레임: 화면이 2프레임 연달아 크게 바뀜(한 프레임만 다른 그림) 또는 화면 전체 밝기가 한 프레임에 계단처럼 바뀜(흐림·어둡게가 페이드 없이 켜짐·꺼짐). 움직이는 자료 화면이면 무시", "") for f in flash]
    rows += [(tt, "effect_off", "medium", f"'{x}': 말 시작보다 {abs(dt):.2f}초 {'늦게' if dt > 0 else '먼저'} 켜짐 (허용 {SYNC_TOL_S}초)", "") for tt, x, dt in off]
    rows += [(c, "split_word", "high" if r is None or r >= 0.3 else "medium", f"말이 끝나기 전에 잘리고 나머지{f' 약 {r:.2f}초' if r else ''}가 카드 뒤 {mmss(b)}에 나옴", "") for c, b, r in split]
    names = {"abrupt_end": "소리 급단절(말끝 잘림 후보)", "abrupt_start": "소리 급시작(편집점 또는 말 시작, --build 로 구분)", "edit_start": "소리 급시작(편집점 툭 튐)", "source_start": "소재 안 소리 시작(편집점 아님)",
             "split_word": "카드에 갈린 말(말끝 잘림)", "flash_frame": "1프레임 튐(번쩍임)", "effect_off": "효과 시각 어긋남", "rephrased": "말을 그대로 잘라 쓰지 않은 문구", "long_silence": "긴 무음",
             "clipping": "클리핑(소리 찢어짐)", "true_peak_over_-1dBTP": "피크 과다", "black_frames": "검은 화면",
             "long_still_screen": "긴 정지 화면", "short_shot": "너무 짧은 샷(화면 튐)",
             "zoom_then_jump": "확대 컷 뒤 점프 컷"}
    if rows:
        L += ["| 시각 | 문제 | 심각도 | 근거 | 그때 말 |", "|---|---|---|---|---|"]
        L += [f"| {mmss(tt)} | {names.get(ty, ty)} | {sev} | {ev} | {w} |" for tt, ty, sev, ev, w in sorted(rows)]
    else:
        L += ["자동 검사에서 문제를 찾지 못했습니다."]
    if info:
        L += ["", "## 참고 (판정에 넣지 않음)", "", "| 시각 | 내용 | 근거 |", "|---|---|---|"]
        L += [f"| {mmss(i['t'])} | {names[i['type']]} | {i['evidence']} |" for i in sorted(info, key=lambda i: i["t"])]
    L += ["", "## 고치는 법 (편집 Claude 용)", "",
          "- 소리 급시작·급단절: 그 편집점 앞뒤 소리에 10~30ms 페이드 또는 크로스페이드를 넣고, 말끝이 잘렸으면 컷을 뒤로 0.1~0.3초 늦춘다.",
          "- 카드에 갈린 말: 앞 클립의 끝과 카드 뒤 클립의 시작을 같은 만큼(근거에 적힌 초 + 0.05) 뒤로 옮긴다. 화면·자막·카드·효과음도 같이 민다. 단어 인식 시각으로 자르지 말고 소리가 조용한 곳에서 자른다.",
          "- 1프레임 튐: 그 프레임 앞뒤를 한 장씩 보고, 컷·효과 시각을 같은 프레임에 맞추거나 튀는 원본 프레임을 건너뛴다.",
          "- 효과 시각 어긋남: 효과의 t 를 그 말의 실제 소리 시작으로 옮긴다.",
          "- 말을 그대로 잘라 쓰지 않은 문구: 뜻이나 숫자가 바뀌었으면 실제 말을 잘라 쓴다. 요약 제목으로 쓴 것이면 그대로 둔다.",
          f"- 긴 정지 화면: {STILL_MAX_S:.0f}초 안에 말에 맞춘 변화(자료 화면 교체, 강조, 천천히 확대)를 넣는다. 일정 간격 기계적 확대는 금지.",
          f"- 너무 짧은 샷: 그 샷을 빼고 앞이나 뒤 샷을 늘려 한 샷으로 합치거나, 컷 지점을 옮겨 {MIN_SHOT_S}초 이상으로 늘린다.",
          f"- 확대 컷 뒤 점프 컷: 확대 컷을 원본 점프 컷 프레임으로 옮겨 한 번에 바뀌게 하거나, 둘 사이를 {MIN_SHOT_S}초 이상 뗀다.",
          "- 긴 무음: 문장 중간이면 0.3초 이하로 줄인다. 의도한 여운이면 그대로 둔다.",
          "- 음량·피크: 위 보정 사본을 쓰거나, 편집 프로그램 마스터에 리미터를 건다.",
          "", f"측정 원자료: `{d}`  ·  도구: video-lab {(LAB / 'VERSION').read_text().strip()}"]
    rep = out / f"{src.stem}_검수.md"
    rep.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"\n판정: {verdict} · 문제 {len(rows)}건 → {rep}" + (f"\n보정 사본 → {mastered}" if mastered else ""))


if __name__ == "__main__":
    main()
