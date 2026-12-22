"""vlab 긴 영상 메모리 수정(조각 계산)이 한 번에 계산할 때와 같은 값을 내는지 확인.

실행: python tests/test_vlab_memory.py   (VLAB_DIR 로 analyze 폴더를 바꿀 수 있다)
정답: 같은 신호를 한 번에 계산한 값(원래 방식). 조각 크기를 일부러 작게 해 경계가 많이 생기게 한다.
- Windows: sliding_window_view(x, size)[::step] 과 같은 창
- clipped_samples / audio(): 조각 크기를 바꿔도 결과 JSON 이 같다
- ChunkedMel: faster-whisper FeatureExtractor 와 같은 log-mel. 행렬곱(BLAS)이 폭에 따라 더하는 순서가 달라 float32 반올림(1e-6 이하)만 다르다 (faster-whisper 없으면 건너뜀)
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

sys.path.insert(0, os.environ.get("VLAB_DIR", str(Path(__file__).resolve().parents[1] / "analyze")))
tmp = Path(tempfile.mkdtemp())
os.environ["VLAB_WORK"] = str(tmp / "work")
import vlab

rng = np.random.default_rng(0)

# 1) Windows: 여러 조각 크기로 나눠 넣어도 원래 창과 같다
for size, step in ((480, 480), (1024, 480)):
    x = rng.standard_normal(50_000).astype(np.float32)
    ref = np.lib.stride_tricks.sliding_window_view(x, size)[::step]
    for cut in (1, 7, 333, 1000, 4096, 60_000):
        w = vlab.Windows(size, step)
        got = np.concatenate([w.push(x[i:i + cut]) for i in range(0, len(x), cut)])
        assert np.array_equal(got, ref), (size, step, cut)
print("Windows ok")

# 2) 합성 영상: 사인파 + 클리핑 구간 + 끊김 + 짧은 타격음 (6초, 스테레오)
v = tmp / "a.mkv"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=gray:s=64x36:r=10:d=6",
                "-f", "lavfi", "-i", "aevalsrc='(1.3*between(t,1,2)+0.5*between(t,3,3.5))*sin(2*PI*330*t)+0.8*between(t,4.5,4.55)*(random(0)-0.5)'"
                "|'0.4*between(t,1,3.5)*sin(2*PI*220*t)':s=48000:d=6",
                "-map", "0", "-map", "1", "-c:v", "libx264", "-c:a", "pcm_f32le", str(v)], check=True)
x, _ = vlab.read_audio(v, mono=False)
ref_clip = int((np.abs(x) >= 0.999).sum())
assert ref_clip > 0
defaults = vlab.iter_audio.__defaults__
results = []
for block in (4 * 997, 4 * 48000, 1 << 24):  # 997 표본 = 창 크기와 안 맞는 조각
    vlab.iter_audio.__defaults__ = (48000, True, block)
    assert vlab.clipped_samples(v) == ref_clip, block
    results.append(json.dumps(vlab.audio(v), sort_keys=True))
vlab.iter_audio.__defaults__ = defaults
assert results[0] == results[1] == results[2]
au = json.loads(results[0])
assert au["onsets"] and au["abrupt"], au["summary"]
print("audio ok: clipped", ref_clip, au["summary"])

# 3) ChunkedMel == FeatureExtractor (조각 500프레임 = 5초, 70초 신호)
try:
    from faster_whisper.feature_extractor import FeatureExtractor
except ImportError:
    print("ChunkedMel skipped (faster-whisper 없음)")
else:
    pcm = (0.1 * rng.standard_normal(70 * 16000) + 0.3 * np.sin(np.arange(70 * 16000) * 0.05)).astype(np.float32)
    pcm[16000 * 30:16000 * 31] = 0  # 무음 구간: log 하한(max-8) 처리 확인
    fe = FeatureExtractor()
    ref = fe(pcm)
    for block in (500, 1234, 6999):
        got = vlab.ChunkedMel(FeatureExtractor(), block=block)(pcm)
        assert got.dtype == ref.dtype and got.shape == ref.shape, (got.shape, ref.shape)
        assert np.abs(got - ref).max() <= 1e-6, (block, float(np.abs(got - ref).max()))  # 값 범위 약 -1~2
    odd = pcm[:16000 * 9 + 77]  # 프레임 경계와 안 맞는 길이, 끝 패딩 없음 → 끝 reflect 가 실제 표본을 쓴다
    for pad in (0, 160):
        got, ref2 = vlab.ChunkedMel(FeatureExtractor(), block=333)(odd, padding=pad), FeatureExtractor()(odd, padding=pad)
        assert got.shape == ref2.shape and np.abs(got - ref2).max() <= 1e-6, pad
    cm = vlab.ChunkedMel(FeatureExtractor())
    assert cm.hop_length == 160 and np.array_equal(cm(pcm[:16000]), fe(pcm[:16000]))  # 짧으면 원본 그대로
    print("ChunkedMel ok", ref.shape)
print("test_vlab_memory ok")
