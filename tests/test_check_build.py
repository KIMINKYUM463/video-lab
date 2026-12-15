"""check_video --build 검사: 급시작 구분(T0054), 효과 시각·잘라 쓰기(T0071), 카드에 갈린 말. 실행: python tests/test_check_build.py"""
import json, sys, tempfile, wave
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "scripts")]
from check_video import late_effects, load_build, rephrased, split_starts, split_words

# 1) T0048 실측 시각: B2 5건은 클립 경계에서 멀고(q05 끝 136.415, q07 끝 204.095), A 1:36.83 은 서론 클립 시작 96.833 위
sec = lambda edges: [{"t0": 0.0, "dur": 235.2, "props": {}, "audio": {"clips": [{"start": a, "dur": b - a} for a, b in edges]}}]
st = lambda *ts: [{"t": t, "type": "abrupt_start"} for t in ts]
bad, info = split_starts(st(79.71, 134.6, 136.25, 136.32, 203.0), sec([(92.073, 132.0), (132.663, 136.415), (200.615, 204.095)]))
assert not bad and len(info) == 5, (bad, info)
end = {"t": 50.0, "type": "abrupt_end"}
bad, info = split_starts(st(96.83) + [end], sec([(96.833, 130.0)]))
assert [i["type"] for i in bad] == ["edit_start", "abrupt_end"] and not info, (bad, info)

# 2) 구간 2개: 두 번째 구간의 시각은 앞 구간 길이(2초)만큼 밀린다
d = Path(tempfile.mkdtemp())
step = lambda *it: {"type": "stepbar", "t0": 0.0, "t1": 7.0, "steps": [{"text": x, "t": t} for x, t in it]}
for n, dur, subs, ev in (("a", 2, "안녕하세요", []),
                         ("b", 8, "링크 클릭하시고 신청하시고 3년을 했습니다 월 천만원 벌어요",
                          [step(("링크 클릭", 1.0), ("신청", 3.0)), {"type": "aside", "t0": 5.0, "t1": 6.0, "text": "3년 차"},
                           {"type": "bigtype", "t0": 6.0, "t1": 7.0, "text": "월 1,000만 원"}])):
    (d / n).mkdir()
    (d / n / "props.json").write_text(json.dumps({"fps": 30, "durationInFrames": dur * 30, "subs": [{"t0": 0, "t1": dur, "text": subs}], "events": ev}), encoding="utf-8")
    (d / n / "audio.json").write_text(json.dumps({"clips": []}), encoding="utf-8")
b = load_build([d / "a", d / "b"])
assert [s["t0"] for s in b] == [0.0, 2.0]
assert rephrased(b) == [(7.0, "3년 차")], rephrased(b)

# 3) '신청' 은 인식 시작 5.0 이지만 앞 0.5초가 무음 → 실제 5.5, 효과(5.0)가 0.5초 먼저. '링크' 는 맞음, '월' 은 말에서 못 찾음
sr = 16000
t = np.arange(10 * sr) / sr
x = np.sin(2 * np.pi * 200 * t) * 0.3 * (((t >= 3.0) & (t < 4.8)) | ((t >= 5.5) & (t < 6.2)))
ws = [{"w": "링크", "t0": 3.0, "t1": 3.5}, {"w": "신청하시고", "t0": 5.0, "t1": 6.2}]
off, n, total = late_effects(b, ws, x.astype(np.float32), sr)
assert (n, total) == (2, 3) and [(o[1], round(o[2], 2)) for o in off] == [("신청", -0.5)], (off, n, total)
# 단어를 0.5초 말하고 쉰 것은 그대로 맞다 (쉼 뒤로 옮기지 않는다)
tone = lambda *on: (np.sin(2 * np.pi * 200 * t) * 0.3 * sum((t >= a) & (t < c) for a, c in on)).astype(np.float32)
assert late_effects(b, ws, tone((3.0, 4.8), (5.0, 5.5), (5.9, 6.2)), sr)[0] == []

# 4) 7편 v5 실제 시각: (효과 글, 효과 t, 첫 단어, 인식 t0, t1, 앞말 꼬리 끝, 쉼 뒤 말 시작). 앞 4개는 앞말 꼬리에 맞춰 이르다
#    (원본 목소리를 쉼에서 잘라 따로 인식해 확인, findings 2026-12-16_sfx_placement.md). 뒤 3개는 맞던 효과다.
for text, te, w, w0, w1, tail, on, early in (
        ("월 1,000만 원", 2.73, "월", 2.72, 3.32, 2.92, 3.21, True), ("링크 클릭", 160.343, "링크에", 160.34, 161.32, 160.66, 160.93, True),
        ("내 수수료", 164.305, "저한테", 164.3, 164.92, 164.5, 164.82, True), ("단 5분", 42.753, "요즘은", 42.7, 43.5, 42.84, 43.15, True),
        ("구매", 163.905, "구매하면", 163.9, 164.3, None, None, False), ("아래 링크 클릭", 267.28, "아래", 266.72, 267.28, 266.94, 267.13, False),
        ("신청", 268.62, "신청,", 268.08, 268.88, 268.3, 268.64, False)):
    o = w0 - 1  # 소리는 단어 1초 앞부터 만든다
    sound = tone((0, 4)) if on is None else tone((0, tail - o), (on - o, 4))
    sec4 = [{"t0": 0.0, "dur": 9.0, "props": {"events": [step((text, te - o))]}}]
    off, n, _ = late_effects(sec4, [{"w": w, "t0": 1.0, "t1": w1 - o}], sound, sr)
    assert n == 1 and bool(off) == early and (not early or abs(off[0][2] - (te - on)) < 0.03), (text, off)

# 5) 카드에 갈린 말: 원본 말은 0~4초·4.5~9초, 카드는 2초. 3.6초에 자르면 말 중간(0.4초 남음), 4.2초는 쉼, 이어 붙인 컷은 카드가 아님
root = Path(tempfile.mkdtemp())
(root / "public").mkdir()
talk = tone((0, 4), (4.5, 9))
with wave.open(str(root / "public" / "talk.wav"), "wb") as f:
    f.setnchannels(1), f.setsampwidth(2), f.setframerate(sr)
    f.writeframes((talk * 32767).astype("<i2").tobytes())


def card(cut, gap, src="talk.wav"):
    clips = [{"src": src, "srcStart": 0.0, "start": 0.0, "dur": cut}, {"src": src, "srcStart": cut, "start": cut + gap, "dur": 9 - cut}]
    i, j = int(cut * sr), int(gap * sr)
    final = np.r_[talk[:i], np.zeros(j, np.float32), talk[i:9 * sr]]
    return split_words([{"dir": root / "build" / "intro", "t0": 0.0, "audio": {"clips": clips}}], final, sr)


for src, by_src in (("talk.wav", 1), ("없는파일.wav", 0)):  # 원본이 없으면 완성 영상 소리로 본다
    bad, n, k = card(3.6, 2.0, src)
    assert (n, k, len(bad)) == (1, by_src, 1) and bad[0][:2] == (3.6, 5.6) and abs(bad[0][2] - 0.4) < 0.05, (src, bad, n, k)
    assert card(4.2, 2.0, src) == ([], 1, by_src), src
assert card(3.6, 0.0) == ([], 0, 0)
print("check build ok")
