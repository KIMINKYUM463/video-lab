"""vlab — 영상 측정 도구 (측정값만 낸다. 해석은 에이전트가 한다).

python analyze/vlab.py probe   VIDEO
python analyze/vlab.py frames  VIDEO [--sheets N]     # 전 프레임 변화량, 컷/전환 이벤트, 이벤트 연속 프레임 시트
python analyze/vlab.py audio   VIDEO                  # LUFS/True Peak, 무음, 급격한 소리 시작·끊김, 효과음 후보(onset)
python analyze/vlab.py words   VIDEO [--model large-v3]  # faster-whisper 단어 타임스탬프
python analyze/vlab.py all     VIDEO                  # 위 전부 + cutqc 리포트
python analyze/vlab.py cutqc   VIDEO                  # 컷 경계 검수 (frames/audio/words 결과 사용)

결과: <work>/<영상이름>/ 아래 JSON·CSV·PNG. work 기본값은 lab/../lab-work (git 밖).
메모리 (2026-12-23): audio·frames 는 조각씩 읽어 영상 길이와 상관없이 프로세스 약 0.7GB, words 의 log-mel 은 ChunkedMel 로 조각 계산
(2시간 21분 실측 mel 1.5GB, 원래 방식은 70분에 4.8GB). 값은 한 번에 계산할 때와 같다.
테스트: python tests/test_vlab.py ; python tests/test_vlab_memory.py
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np

LAB = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("VLAB_WORK", LAB.parent / "lab-work"))


def out_dir(video):
    d = WORK / Path(video).stem
    d.mkdir(parents=True, exist_ok=True)
    return d


def save(d, name, obj):
    (d / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    return obj


def load(d, name):
    p = d / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


# ---------- probe ----------
def probe(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(video)],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    j = json.loads(r.stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v["avg_frame_rate"].split("/"))
    fps = num / den if den else 0
    dur = float(j["format"]["duration"])
    meta = {
        "file": str(Path(video).resolve()), "duration_s": dur, "fps": round(fps, 4),
        "frames_est": int(v.get("nb_frames") or round(dur * fps)),
        "width": v["width"], "height": v["height"], "aspect": f'{v["width"]}:{v["height"]}',
        "vcodec": v["codec_name"], "pix_fmt": v.get("pix_fmt"),
        "audio": a and {"codec": a["codec_name"], "sample_rate": int(a["sample_rate"]), "channels": a["channels"]},
        "bitrate_kbps": int(j["format"].get("bit_rate", 0)) // 1000,
    }
    return save(out_dir(video), "probe.json", meta)


# ---------- frames ----------
def read_gray(video, w=160):
    meta = probe(video)
    h = int(round(meta["height"] * w / meta["width"] / 2) * 2)
    # passthrough: VFR 원본에서 rawvideo 기본(cfr)이 프레임을 복제해 번호가 밀린다 (T1 69127→69130, T0022)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-fps_mode", "passthrough", "-vf", f"scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n = w * h
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w)
    p.wait()


def detect_events(diff, fps, area=None):
    """diff: 프레임 i와 i-1의 평균 절대차(0~255). area: 20레벨 넘게 바뀐 픽셀 비율.
    하드 변화 = 앞뒤보다 3배 이상 튀는 한 프레임 스파이크. 각 하드 변화에 kind(scene|motion)를 붙인다 (아래 주석).
    흰 배경 설명 영상은 장면 전환도 diff 3~15 수준이라 절대 문턱을 높게 두면 놓친다 (wingsfarm-e20 실측)."""
    area = np.zeros_like(diff) if area is None else area
    med = float(np.median(diff))
    mad = float(np.median(np.abs(diff - med))) + 1e-6
    hi = max(2.5, med + 12 * mad)    # 하드 변화 최소값
    lo = max(3.0, med + 4 * mad)     # 움직임 구간 기준
    cuts, runs = [], []
    for i in range(1, len(diff) - 1):
        if diff[i] >= hi and diff[i] > 3 * max(diff[i - 1], diff[i + 1], 0.5):
            cuts.append({"frame": i, "t": round(i / fps, 3), "diff": round(float(diff[i]), 2), "area": round(float(area[i]), 3)})
    # 종류 구분 (T0003): scene = 정지한 1초 뒤의 변화(앞 1초 움직인 프레임 비율 < 0.3), motion = 움직임 도중의 변화.
    # 그래픽 영상에서 motion = 재생 중인 화면녹화·클립 안 페이지 변화 (wingsfarm-e20: 장면 전환 29/31 이 0.0, 클립 안 변화 37개 모두 >= 0.48).
    # 실사(인터뷰)는 늘 움직이므로 카메라 컷도 motion 이 된다 → 실사에서 scene/motion 비율은 장면 전환 통계로 쓰지 않는다.
    # 면적 비율로는 구분 안 됨 (흰 배경 장면 전환 area 0.04~0.13 < 클립 안 변화).
    active = diff > 0.05
    w = max(1, int(round(fps)))
    for c in cuts:
        pre = active[max(1, c["frame"] - w):c["frame"] - 1]
        c["kind"] = "scene" if pre.size == 0 or pre.mean() < 0.3 else "motion"
    i = 0
    cutset = {c["frame"] for c in cuts}
    while i < len(diff):
        if diff[i] >= lo and i not in cutset:
            j = i
            while j + 1 < len(diff) and diff[j + 1] >= lo and (j + 1) not in cutset:
                j += 1
            if j - i + 1 >= 3:
                runs.append({"start_frame": i, "end_frame": j, "t0": round(i / fps, 3), "t1": round(j / fps, 3),
                             "frames": j - i + 1, "peak": round(float(diff[i:j + 1].max()), 2),
                             "mean": round(float(diff[i:j + 1].mean()), 2)})
            i = j + 1
        else:
            i += 1
    return {"thresholds": {"median": round(med, 3), "mad": round(mad, 3), "cut": round(hi, 2), "motion": round(lo, 2)},
            "static_frame_ratio": round(float(np.mean(~active)), 3), "cuts": cuts, "motion_runs": runs}


def frames(video, sheets=12):
    meta = probe(video)
    fps = meta["fps"]
    prev, diff, area, luma = None, [], [], []
    for f in read_gray(video):
        f32 = f.astype(np.int16)
        ad = np.zeros_like(f32) if prev is None else np.abs(f32 - prev)
        diff.append(float(ad.mean()))
        area.append(float((ad > 20).mean()))
        luma.append(float(f.mean()))
        prev = f32
    diff, area = np.array(diff), np.array(area)
    d = out_dir(video)
    np.savetxt(d / "frame_diff.csv", np.c_[np.arange(len(diff)), np.arange(len(diff)) / fps, diff, area, luma],
               delimiter=",", header="frame,t,diff,area,luma", fmt=["%d", "%.4f", "%.3f", "%.4f", "%.2f"], comments="")
    ev = detect_events(diff, fps, area)
    cuts = ev["cuts"]
    gaps = np.diff([0] + [c["t"] for c in cuts] + [meta["duration_s"]])
    black = [i for i, l in enumerate(luma) if l < 8]
    kinds = [c["kind"] for c in cuts]
    short = abs(len(diff) - meta["frames_est"]) > max(5, 0.005 * meta["frames_est"])
    if short:  # ZH9R0-CP0Ms: AV1 디코딩이 45192/78930 에서 끊겼는데 아무 표시가 없었다
        print(f"WARNING {Path(video).name}: 디코딩 {len(diff)}프레임 / 예상 {meta['frames_est']} - 중간에 끊겼거나 VFR. 뒤쪽 이벤트·shot_len 믿지 말 것", file=sys.stderr)
    ev["summary"] = {"frames_decoded": len(diff), "frames_expected": meta["frames_est"], "hard_change_count": len(cuts),
                     "scene_change_count": kinds.count("scene"), "motion_change_count": kinds.count("motion"),
                     "motion_run_count": len(ev["motion_runs"]),
                     "shot_len_s": {"mean": round(float(gaps.mean()), 3), "median": round(float(np.median(gaps)), 3),
                                    "p10": round(float(np.percentile(gaps, 10)), 3), "p90": round(float(np.percentile(gaps, 90)), 3)},
                     "black_frames": len(black), "black_first": black[:10],
                     "decode_incomplete": short}
    save(d, "frames.json", ev)
    if sheets:
        pick = sorted(cuts, key=lambda c: -c["diff"])[:sheets]
        times = frame_times(video)
        for c in pick:
            contact_sheet(video, c["frame"] - 2, 6, fps, d / "sheets" / f"cut_{c['frame']:06d}.png", times=times)
    return ev


def frame_times(video):
    """표시 순서 프레임 시각(초, 파일 시작 시각 기준). 패킷만 읽어 디코딩 없이 빠르다. 프레임 번호 = 이 목록의 위치 (passthrough 디코딩과 같음)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    t = sorted(float(x) for x in r.stdout.split() if x.strip() not in ("", "N/A"))
    st = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=start_time", "-of", "csv=p=0", str(video)],
                        capture_output=True, text=True).stdout.strip()
    st = float(st) if st not in ("", "N/A") else 0.0
    return [x - st for x in t]


def contact_sheet(video, start_frame, n, fps, path, w=480, times=None):
    """start_frame부터 n장 연속 프레임을 가로로 붙인 PNG. 파일명의 프레임 = 왼쪽에서 3번째 칸 (start=cut-2).
    탐색 시각 = 그 프레임의 실제 시각 - 반 프레임. (f/fps 로 찍으면 fps 가 29.97/23.976 처럼 반올림돼 있어 한 프레임 뒤로 밀린다 — T0041 발견)"""
    path.parent.mkdir(parents=True, exist_ok=True)
    start_frame = max(0, start_frame)
    if times and start_frame < len(times):
        gap = (times[start_frame + 1] - times[start_frame]) if start_frame + 1 < len(times) else 1 / fps
        ss = max(0.0, times[start_frame] - gap / 2)
    else:
        ss = max(0.0, (start_frame - 0.5) / fps)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.4f}", "-i", str(video),
                    "-frames:v", "1", "-update", "1", "-vf", f"scale={w}:-2,pad=iw+4:ih+4:2:2:white,tile={n}x1",
                    str(path)], check=True)


# ---------- audio ----------
def read_audio(video, sr=48000, mono=True):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), *(["-ac", "1"] if mono else []), "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32), sr


def iter_audio(video, sr=48000, mono=True, block=1 << 24):
    """read_audio 와 같은 표본을 block 바이트씩 낸다. 긴 영상도 메모리가 일정하다
    (2시간 스테레오를 한 번에 읽다 subprocess 버퍼에서 MemoryError, 2026-12-19 C6xlOsQFyOQ)."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), *(["-ac", "1"] if mono else []), "-ar", str(sr), "-f", "f32le", "-"],
                         stdout=subprocess.PIPE)
    rest = b""
    while b := p.stdout.read(block):
        b = rest + b
        k = len(b) // 4 * 4
        rest = b[k:]
        yield np.frombuffer(b[:k], np.float32)
    if p.wait():
        raise subprocess.CalledProcessError(p.returncode, "ffmpeg")


class Windows:
    """조각으로 들어오는 표본을 원본 sliding_window_view(x, size)[::step] 과 같은 창으로 자른다 (경계에 걸친 창은 다음 조각에서)."""
    def __init__(self, size, step):
        self.size, self.step, self.buf = size, step, np.zeros(0, np.float32)

    def push(self, b):
        buf = np.concatenate([self.buf, b])
        n = max(0, (len(buf) - self.size) // self.step + 1)
        self.buf = buf[n * self.step:]
        if not n:
            return np.zeros((0, self.size), np.float32)
        return np.lib.stride_tricks.sliding_window_view(buf, self.size)[::self.step][:n]


def clipped_samples(video):
    # 원래 채널 그대로 센다. 모노 다운믹스 값으로 세면 없는 클리핑이 잡힌다 (wingsfarm-e20: 다운믹스 3개, 실제 0개).
    return int(sum((np.abs(x) >= 0.999).sum() for x in iter_audio(video, mono=False)))


def loudness(video):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    g = lambda k: (m := re.search(k + r":\s+(-?[\d.]+|-inf)", tail)) and float(m.group(1))
    return {"integrated_lufs": g("I"), "lra_lu": g("LRA"), "true_peak_dbtp": g("Peak")}


def rms_db(x, sr, win_ms=10):
    n = int(sr * win_ms / 1000)
    m = len(x) // n
    r = np.sqrt((x[: m * n].reshape(m, n) ** 2).mean(1) + 1e-12)
    return 20 * np.log10(r), n


def audio(video):
    sr, nfft = 48000, 1024
    hop = int(sr * 10 / 1000)  # rms_db 의 10ms 창
    # 조각씩 읽어 계산: 전체를 한 번에 올리면 2시간 영상에서 수 GB 를 써서 측정이 죽었다 (2026-12-06, 12-19). 값은 한 번에 할 때와 같다 (tests/test_vlab_memory.py).
    rw, fw = Windows(hop, hop), Windows(nfft, hop)
    han = np.hanning(nfft).astype(np.float32)
    dbs, parts, prev = [], [], None
    for x in iter_audio(video, sr):
        dbs.append(rms_db(rw.push(x).ravel(), sr)[0])
        w = fw.push(x)
        if not len(w):
            continue
        s = np.log1p(np.abs(np.fft.rfft(w * han, axis=1)))  # 효과음/타격 후보: spectral flux
        if prev is not None:
            s = np.vstack([prev, s])
        parts.append(np.maximum(np.diff(s, axis=0), 0).sum(1))
        prev = s[-1:]
    db = np.concatenate(dbs)
    t = lambda i: round(i * hop / sr, 3)
    speech = float(np.percentile(db, 90))
    floor = speech - 35
    # 무음 구간 (150ms 이상)
    sil, i = [], 0
    while i < len(db):
        if db[i] < floor:
            j = i
            while j + 1 < len(db) and db[j + 1] < floor:
                j += 1
            if (j - i + 1) * 10 >= 150:
                sil.append({"t0": t(i), "t1": t(j + 1), "ms": (j - i + 1) * 10})
            i = j + 1
        else:
            i += 1
    # 급격한 끊김/시작: 10ms 안에 30dB 이상 변화 (자연 감쇠는 보통 30~100ms에 걸침)
    abrupt = []
    for k in range(1, len(db)):
        if db[k - 1] > speech - 20 and db[k] < db[k - 1] - 30:
            abrupt.append({"t": t(k), "kind": "abrupt_end", "from_db": round(float(db[k - 1]), 1), "to_db": round(float(db[k]), 1)})
        elif db[k] > speech - 20 and db[k - 1] < db[k] - 30:
            abrupt.append({"t": t(k), "kind": "abrupt_start", "from_db": round(float(db[k - 1]), 1), "to_db": round(float(db[k]), 1)})
    flux = np.concatenate(parts)
    fmed, fmad = np.median(flux), np.median(np.abs(flux - np.median(flux))) + 1e-9
    onsets = [{"t": t(k + 1), "strength": round(float((flux[k] - fmed) / fmad), 1)}
              for k in range(1, len(flux) - 1)
              if flux[k] > fmed + 10 * fmad and flux[k] >= flux[k - 1] and flux[k] > flux[k + 1]]
    res = {"sample_rate": sr, "speech_level_dbfs_p90": round(speech, 1), "silence_floor_db": round(floor, 1),
           **loudness(video), "clipped_samples": clipped_samples(video),
           "silences": sil, "abrupt": abrupt, "onsets": onsets,
           "summary": {"silence_count": len(sil), "silence_total_s": round(sum(s["ms"] for s in sil) / 1000, 2),
                       "abrupt_end": sum(a["kind"] == "abrupt_end" for a in abrupt),
                       "abrupt_start": sum(a["kind"] == "abrupt_start" for a in abrupt), "onset_count": len(onsets)}}
    return save(out_dir(video), "audio.json", res)


# ---------- words ----------
def _cuda_dlls():
    # ctranslate2 GPU는 cuBLAS/cuDNN DLL이 필요. 따로 설치 안 하고 torch가 들고 있는 것을 쓴다 (VLAB_CUDA_DLLS로 덮어쓰기).
    cands = [os.environ.get("VLAB_CUDA_DLLS", ""), str(Path.home() / ".shopping-shorts/venv/Lib/site-packages/torch/lib")]
    for c in cands:
        if c and Path(c).is_dir() and hasattr(os, "add_dll_directory"):
            os.add_dll_directory(c)
            os.environ["PATH"] = c + os.pathsep + os.environ["PATH"]


class ChunkedMel:
    """faster-whisper FeatureExtractor 를 감싸 같은 log-mel 을 block 프레임씩 계산한다.
    원본은 영상 전체 STFT 를 한 번에 만들어 2시간 영상에서 2GB 넘는 배열 할당에 실패했다
    (2026-12-18 4PvOQJsgFCg "Unable to allocate 2.06 GiB ... (1, 691218, 400)"). STFT 는 원본과 비트 단위로 같고, mel 행렬곱만 BLAS 덧셈 순서 차이로 float32 반올림(1e-6 이하)이 다르다 (tests/test_vlab_memory.py)."""
    def __init__(self, fe, block=20000):
        self.fe, self.block = fe, block

    def __getattr__(self, k):
        return getattr(self.fe, k)

    def __call__(self, waveform, padding=160, chunk_length=None):
        fe = self.fe
        if chunk_length is not None:
            fe.n_samples = chunk_length * fe.sampling_rate
            fe.nb_max_frames = fe.n_samples // fe.hop_length
        x = np.asarray(waveform, np.float32)
        h, L = fe.n_fft // 2, len(x) + (padding or 0)  # 원본: 뒤에 0 을 padding 개 붙이고 양쪽 h 개 reflect 패딩 (전체 복사본은 만들지 않는다)
        n = (L + 2 * h - fe.n_fft) // fe.hop_length  # 원본 stft 프레임 수 - 1 (원본은 마지막 프레임을 버린다)
        if n <= self.block:
            return fe(waveform, padding, chunk_length)
        window = np.hanning(fe.n_fft + 1)[:-1].astype("float32")
        parts = []
        for f0 in range(0, n, self.block):
            f1 = min(n, f0 + self.block)
            idx = np.arange(f0 * fe.hop_length, (f1 - 1) * fe.hop_length + fe.n_fft) - h
            idx = np.abs(idx)  # 앞쪽 reflect
            idx = np.where(idx >= L, 2 * (L - 1) - idx, idx)  # 뒤쪽 reflect
            seg = np.where(idx < len(x), x[np.minimum(idx, len(x) - 1)], np.float32(0))
            st = fe.stft(seg, fe.n_fft, fe.hop_length, window=window, center=False, return_complex=True).astype("complex64")
            parts.append(np.log10(np.clip(fe.mel_filters @ (np.abs(st) ** 2), a_min=1e-10, a_max=None)))
        log_spec = np.concatenate(parts, axis=1)
        del parts
        np.maximum(log_spec, log_spec.max() - 8.0, out=log_spec)
        log_spec += 4.0
        log_spec /= 4.0
        return log_spec


def words(video, model="large-v3", lang="ko"):
    _cuda_dlls()
    from faster_whisper import WhisperModel
    pcm, _ = read_audio(video, 16000)  # faster-whisper 내장 디코더(PyAV) 버전 충돌을 피해 ffmpeg로 직접 디코딩
    errs = []
    for dev, ct in (("cuda", "float16"), ("cpu", "int8")):
        try:
            m = WhisperModel(model, device=dev, compute_type=ct)
            m.feature_extractor = ChunkedMel(m.feature_extractor)
            segs, info = m.transcribe(pcm, language=lang, word_timestamps=True, vad_filter=False)
            segs = list(segs)
            break
        except RuntimeError as e:
            errs.append(f"{dev}: {e}")
            print(f"{dev} 실패 → 다음 장치: {e}", file=sys.stderr)
    else:
        raise RuntimeError("Whisper 가 cuda·cpu 모두 실패: " + " | ".join(errs))
    out = []
    for s in segs:
        out.append({"t0": round(s.start, 3), "t1": round(s.end, 3), "text": s.text.strip(),
                    "words": [{"w": w.word.strip(), "t0": round(w.start, 3), "t1": round(w.end, 3), "p": round(w.probability, 3)} for w in s.words]})
    return save(out_dir(video), "words.json", {"model": model, "device": dev, "language": info.language, "segments": out})


# ---------- cut QC ----------
def cutqc(video):
    d = out_dir(video)
    fr, au, wd = load(d, "frames.json"), load(d, "audio.json"), load(d, "words.json")
    if not (fr and au):
        sys.exit("frames/audio 먼저 실행")
    allw = [w for s in (wd or {}).get("segments", []) for w in s["words"]]
    near = lambda t: [w for w in allw if w["t0"] - 0.15 <= t <= w["t1"] + 0.15]
    issues = []
    for a in au["abrupt"]:
        ws = near(a["t"])
        # 끝 끊김(말끝 잘림 후보)이 핵심. 시작 급등은 ㅋ·ㅌ 같은 파열음에서도 자연히 생겨 낮게 둔다.
        sev = ("high" if ws else "medium") if a["kind"] == "abrupt_end" else "low"
        issues.append({"t": a["t"], "type": a["kind"], "severity": sev,
                       "evidence": f'{a["from_db"]}dB → {a["to_db"]}dB in 10ms',
                       "words": " ".join(w["w"] for w in ws)})
    # 발화 도중 화면 컷은 문제로 잡지 않는다: 대형 인터뷰 채널은 화면 컷의 72~92%를 말 도중에 둔다 (2026-12-04 실측, CT-001).
    # 문제는 '소리'가 잘릴 때이고, 그건 위 abrupt_end 가 잡는다.
    for s in au["silences"]:
        if s["ms"] >= 1200:
            issues.append({"t": s["t0"], "type": "long_silence", "severity": "medium", "evidence": f'{s["ms"]}ms', "words": ""})
    if au["true_peak_dbtp"] is not None and au["true_peak_dbtp"] > -1.0:
        issues.append({"t": 0, "type": "true_peak_over_-1dBTP", "severity": "medium", "evidence": str(au["true_peak_dbtp"]), "words": ""})
    if au["clipped_samples"]:
        issues.append({"t": 0, "type": "clipping", "severity": "high", "evidence": f'{au["clipped_samples"]} samples', "words": ""})
    if fr["summary"]["black_frames"]:
        issues.append({"t": fr["summary"]["black_first"][0] / probe(video)["fps"], "type": "black_frames", "severity": "medium",
                       "evidence": f'{fr["summary"]["black_frames"]} frames', "words": ""})
    issues.sort(key=lambda i: i["t"])
    save(d, "cutqc.json", issues)
    lines = [f"# cutqc — {Path(video).name}", "",
             f'LUFS {au["integrated_lufs"]} · TruePeak {au["true_peak_dbtp"]} dBTP · hard changes {fr["summary"]["hard_change_count"]} (scene {fr["summary"].get("scene_change_count", "?")}) · '
             f'words {len(allw)} · issues {len(issues)}', "",
             "> 자동 탐지 후보다. 각 항목은 해당 구간을 듣고/프레임을 보고 사람이든 qc 에이전트든 확인해야 확정된다.", "",
             "| t(s) | type | sev | evidence | words |", "|---|---|---|---|---|"]
    lines += [f'| {i["t"]:.2f} | {i["type"]} | {i["severity"]} | {i["evidence"]} | {i["words"]} |' for i in issues]
    (d / "cutqc.md").write_text("\n".join(lines), encoding="utf-8")
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["probe", "frames", "audio", "words", "cutqc", "all"])
    ap.add_argument("video")
    ap.add_argument("--sheets", type=int, default=12)
    ap.add_argument("--model", default="large-v3")
    a = ap.parse_args()
    if not Path(a.video).exists():
        sys.exit(f"없음: {a.video}")
    sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd in ("probe", "all"):
        print(json.dumps(probe(a.video), ensure_ascii=False))
    if a.cmd in ("frames", "all"):
        print(json.dumps(frames(a.video, a.sheets)["summary"], ensure_ascii=False))
    if a.cmd in ("audio", "all"):
        r = audio(a.video)
        print(json.dumps({k: r[k] for k in ("integrated_lufs", "true_peak_dbtp", "clipped_samples", "summary")}, ensure_ascii=False))
    if a.cmd in ("words", "all"):
        r = words(a.video, a.model)
        print(f'words: {sum(len(s["words"]) for s in r["segments"])} on {r["device"]}')
    if a.cmd in ("cutqc", "all"):
        print(f"cutqc issues: {len(cutqc(a.video))} → {out_dir(a.video) / 'cutqc.md'}")


if __name__ == "__main__":
    main()
