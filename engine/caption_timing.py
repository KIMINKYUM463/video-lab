"""대사 자막이 말보다 이르게 뜨는 것 고치기: 줄 첫 단어의 STT 시작에 붙은 앞말 꼬리·쉼을 떼고 실제 말 시작 LEAD_S 전에 띄운다.

python engine/caption_timing.py <구간 props.json> --words words.json --audio 구간소리 [--offset 초] [--audio-offset 초] -o 새props.json
--words/--offset/--audio-offset 뜻은 scripts/plan_effects.py 와 같다. 자막(subs)의 t0·t1 만 바뀌고 입력 파일은 그대로다.
근거: research/findings/2026-12-16_subtitle_timing.md
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from plan_effects import load_audio, speech_start

LEAD_S = 0.1      # 레퍼런스 189편: 쉼 뒤 자막은 말 시작보다 중앙 0.11초 먼저 뜬다
MIN_SHOW_S = 0.8  # 늦춰서 이보다 짧아지면 덜 늦춘다


def refine_subs(subs, words, audio, sr, offset=0.0, words_offset=0.0):
    """보정한 새 목록을 낸다. 늦추기만 하므로 겹침이 새로 생기지 않는다. 앞 줄이 붙어 있었으면 새 시각까지 남겨 빈틈도 없다.
    시작이 인식 단어 시작과 0.05초 넘게 다른 줄(손으로 맞춘 줄)은 그대로 둔다.
    audio: 모노 float 배열(시각 = props 시각 + offset). words: vlab words(words 시각 + words_offset = props 시각)."""
    span = [(w["t0"] + words_offset, w["t1"] + words_offset) for seg in words["segments"] for w in seg["words"]]
    out = [dict(s) for s in subs]
    for i, s in enumerate(out):
        t = s["t0"]
        start, end = min(span, key=lambda w: abs(w[0] - t), default=(9e9, 0))
        if abs(start - t) > 0.05:
            continue
        new = speech_start(audio, sr, t + offset, end + offset, end + 0.5 + offset) - offset - LEAD_S
        new = round(min(new, s["t1"] - MIN_SHOW_S), 3)
        if new <= t:
            continue
        if i and abs(out[i - 1]["t1"] - t) < 0.005:
            out[i - 1]["t1"] = new
        s["t0"] = new
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("props"); ap.add_argument("--words", required=True); ap.add_argument("--audio", required=True)
    ap.add_argument("--offset", type=float, default=0.0); ap.add_argument("--audio-offset", type=float, default=0.0)
    ap.add_argument("-o", required=True)
    a = ap.parse_args()
    if Path(a.o).resolve() == Path(a.props).resolve():
        ap.error("입력과 출력이 같은 파일이다")
    props, words = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (a.props, a.words))
    old = props["subs"]
    props["subs"] = refine_subs(old, words, *load_audio(a.audio), a.audio_offset, a.offset)
    Path(a.o).write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    moved = [(o["t0"], n["t0"], n["text"]) for o, n in zip(old, props["subs"]) if n["t0"] != o["t0"]]
    print("\n".join(f"{x:.2f} → {y:.2f}  {t}" for x, y, t in moved))
    print(f"자막 {len(old)}줄 중 {len(moved)}줄 늦춤")


if __name__ == "__main__":
    main()
