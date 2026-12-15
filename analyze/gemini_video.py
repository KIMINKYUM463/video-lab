"""Gemini 로 유튜브 영상을 다운로드 없이 분석 (공식 YouTube URL 입력).

python analyze/gemini_video.py <영상ID 또는 URL> [--model gemini-flash-latest] [--fps 0.5] [--res low] [--start 초 --end 초] [--prompt-file 파일]
토큰 절약: 필요한 구간만(--start/--end), 낮은 fps(기본 0.5), 글자만 읽을 땐 --model gemini-flash-lite-latest
→ ../lab-work/<영상ID>/gemini.json (원문 응답 + 사용 토큰)

역할 분담 (CLAUDE.md): Gemini 는 '내용·구성·자막 문구·편집 의도 가설'용. 초당 약 1장만 보므로
프레임 단위 시각·픽셀·음량 수치는 vlab/subs 측정값을 쓰고, Gemini 수치는 '추정'으로만 기록한다.
키: lab/.env 의 GEMINI_API_KEY (git 제외). 유료 API — 호출마다 usage 를 logs/gemini_usage.jsonl 에 남긴다.
"""
import argparse, datetime as dt, json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("VLAB_WORK", LAB.parent / "lab-work"))

PROMPT = """너는 유튜브 인터뷰·정보 영상의 편집을 역설계하는 분석가다. 영상 전체를 보고 아래 JSON 만 출력하라 (설명 문장 금지).
시각은 영상 시작 기준 초(숫자). 확실하지 않으면 confidence 를 low 로 두고, 보지 못한 것은 지어내지 마라.
{
 "format": "인터뷰(진행자+게스트)|1인 인터뷰|강의|기타",
 "people": [{"role":"진행자|게스트|기타","on_screen_name_caption":"화면에 뜬 이름표 문구 또는 null"}],
 "hook_first_30s": {"what_happens":"...", "captions_shown":["..."], "techniques":["..."]},
 "sections": [{"t0":0,"t1":0,"topic":"...","how_marked":"질문자막|타이틀카드|없음|기타"}],
 "captions": {
   "dialogue_subtitles": "모든 발화|일부|없음",
   "dialogue_style": "글꼴 굵기·색·테두리·위치를 말로 묘사",
   "special_captions": [{"t":0,"type":"질문|후킹|강조|상황설명|이름표|홍보|기타","text":"화면 문구 그대로","confidence":"high|medium|low"}]
 },
 "broll_and_graphics": [{"t0":0,"t1":0,"what":"...","purpose_guess":"..."}],
 "camera": {"angles":"사용된 앵글 종류","switch_pattern":"화자 전환 시 앵글 전환 방식 묘사"},
 "sound": {"bgm":"있음/없음/구간","sfx_examples":[{"t":0,"what":"..."}]},
 "editing_notes": ["눈에 띄는 편집 기법과 그렇게 했을 이유(가설)"],
 "things_not_determinable": ["이 방식으로 판단할 수 없었던 것"]
}"""


def key():
    for l in (LAB / ".env").read_text(encoding="utf-8").splitlines():
        if l.startswith("GEMINI_API_KEY="):
            return l.split("=", 1)[1].strip()
    sys.exit("lab/.env 에 GEMINI_API_KEY 없음")


TIME_KEYS = {"t", "t0", "t1", "hook_ends_t"}


def _times(obj):
    """(담긴 dict, 키, 값) 을 모두 낸다"""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in TIME_KEYS and isinstance(v, (int, float)): yield obj, k, v
            else: yield from _times(v)
    elif isinstance(obj, list):
        for v in obj: yield from _times(v)


def fix_mss(obj, start, end):
    """Gemini 가 1분 57초를 157 로 적는 오류를 117 로 고친다(제자리). 고친 개수를 돌려준다.
    61~99 값이 하나라도 있으면 진짜 초로 적은 응답이라 건드리지 않는다 (2026-12-16 격자 대조 52/52)."""
    if start or not end or not 60 < end <= 120: return 0
    ts = list(_times(obj))
    late = [x for x in ts if x[2] >= 100]
    if any(60 < v < 100 for _, _, v in ts): return 0
    if not any(v > 120 for _, _, v in late): return 0  # 100~120 뿐이면 어느 쪽인지 알 수 없다
    if any(v >= 160 and v != 200 for _, _, v in late): return 0
    for d, k, v in late: d[k] = v // 100 * 60 + v % 100  # 2분 정각은 200
    return len(late)


def out_of_range(obj, start, end, tol=1.0, path=""):
    """요청 구간 밖 시각 목록 [(경로, 값)]. T0021 4차: 0~120s 요청에 144~199s 를 지어낸 응답 3/4편."""
    if start is None and end is None: return []
    lo, hi = (start or 0) - tol, (float("inf") if end is None else end + tol)
    bad = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in TIME_KEYS and isinstance(v, (int, float)) and not lo <= v <= hi:
                bad.append((f"{path}.{k}", v))
            else:
                bad += out_of_range(v, start, end, tol, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj): bad += out_of_range(v, start, end, tol, f"{path}[{i}]")
    return bad


def run(vid,model="gemini-flash-latest", fps=0.5, res="low", prompt=PROMPT, tries=3, start=None, end=None):
    vid = re.sub(r".*(?:v=|youtu\.be/)", "", vid)[:11]
    url = f"https://www.youtube.com/watch?v={vid}"
    vm = {"fps": fps}
    if start is not None: vm["start_offset"] = f"{start}s"
    if end is not None: vm["end_offset"] = f"{end}s"
    body = {"contents": [{"parts": [{"file_data": {"file_uri": url}, "video_metadata": vm}, {"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2,
                                 "mediaResolution": {"low": "MEDIA_RESOLUTION_LOW", "medium": "MEDIA_RESOLUTION_MEDIUM"}[res]}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 data=json.dumps(body).encode(), headers={"x-goog-api-key": key(), "Content-Type": "application/json"})
    for i in range(tries):
        t0 = time.time()
        try:
            r = json.load(urllib.request.urlopen(req, timeout=900))
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:500]
            if e.code in (429, 500, 503) and i < tries - 1:  # 한도·일시 오류만 재시도
                time.sleep(30 * (i + 1)); continue
            sys.exit(f"Gemini HTTP {e.code}: {msg}")
    text = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
    try:
        parsed = json.loads(text)
    except Exception:
        parsed = None
    usage = r.get("usageMetadata", {})
    rec = {"video": vid, "model": model, "fps": fps, "media_resolution": res, "start": start, "end": end, "seconds": round(time.time() - t0, 1),
           "usage": usage, "at": dt.datetime.now().isoformat(timespec="seconds")}
    d = WORK / vid
    d.mkdir(parents=True, exist_ok=True)
    name = "gemini.json" if start is None and end is None else f"gemini_{start}-{end}.json"
    fixed = fix_mss(parsed, start, end)
    oor = out_of_range(parsed, start, end)
    if oor: print(f"경고: 요청 구간 밖 시각 {len(oor)}개 (지어낸 시각일 수 있음): {oor[:5]}")
    (d / name).write_text(json.dumps({**rec, "result": parsed, "raw": None if parsed else text, "out_of_range": oor, "mss_fixed": fixed},
                                              ensure_ascii=False, indent=1), encoding="utf-8")
    (LAB / "logs").mkdir(exist_ok=True)
    with open(LAB / "logs" / "gemini_usage.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec, parsed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--model", default="gemini-flash-latest")
    ap.add_argument("--fps", type=float, default=0.5); ap.add_argument("--res", default="low", choices=["low", "medium"])
    ap.add_argument("--start", type=float); ap.add_argument("--end", type=float); ap.add_argument("--prompt-file")
    a = ap.parse_args()
    pr = Path(a.prompt_file).read_text(encoding="utf-8") if a.prompt_file else PROMPT
    rec, parsed = run(a.video, a.model, a.fps, a.res, pr, start=a.start, end=a.end)
    print(json.dumps({k: rec[k] for k in ("video", "model", "seconds", "usage")}, ensure_ascii=False))
    print("JSON 파싱", "성공" if parsed else "실패 — gemini.json 의 raw 확인")
