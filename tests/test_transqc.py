"""transqc 합성 테스트: 검은 프레임, 확대 뒤 한 프레임 튐, 디졸브 어두운 판이 각각 후보로 나와야 하고 정지 화면엔 후보가 없어야 한다."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analyze"))
import transqc

def clip(n=300):
    rng = np.random.default_rng(1)
    a = rng.integers(60, 200, (108, 192)).astype(np.float32)
    return a, np.repeat(a[None], n, 0)

def kinds(g):
    return [(r["type"], r["f0"], r["f1"]) for r in transqc.detect(g)]

def main():
    a, g = clip()
    assert kinds(g.astype(np.uint8)) == [], "정지 화면에 후보가 나옴"
    # (a) 검은 3프레임
    x = g.copy(); x[50:53] = 3
    assert any("black" in t and f0 == 50 for t, f0, _ in kinds(x.astype(np.uint8))), kinds(x.astype(np.uint8))
    # (e) 12프레임 부드러운 변화(0 에서 시작) 후 한 프레임에 원래로 복귀
    b = np.random.default_rng(2).integers(60, 200, (108, 192)).astype(np.float32)
    x = g.copy()
    for k in range(1, 13):
        al = 0.8 * (k / 12) ** 2
        x[100 + k] = a * (1 - al) + b * al
    r = kinds(x.astype(np.uint8))
    assert any("pop" in t and f1 == 113 for t, _, f1 in r), r
    # (d) 밝은 화면 사이 어두운 판 8프레임(평균 밝기 24 이상) -> dip
    x = g.copy(); x[200:208] = 60
    r = kinds(x.astype(np.uint8))
    assert any("dip" in t for t, _, _ in r), r
    # (2차) 얼굴 카메라처럼 한쪽만 바뀌며 튀는 것은 pop 이 아니다
    y = g.copy()
    for k in range(1, 13):
        al = 0.8 * (k / 12) ** 2
        y[100 + k][:, :64] = (a * (1 - al) + b * al)[:, :64]
    assert not any("pop" in t for t, _, _ in kinds(y.astype(np.uint8))), kinds(y.astype(np.uint8))
    # (2차) 카드 번쩍: 9프레임 동안 다른 화면이 떴다가 원래로 -> 3x3 칸 3개 이상 되돌아옴 -> tier A2
    z = g.copy(); z[101:110] = b
    r = [(x["tier"], x["f0"]) for x in transqc.detect(z.astype(np.uint8))]
    assert any(t == "A2" for t, _ in r), r
    # (2차) 어두운 팝업: 모양 그대로 어두워지면 dip 이 아니다
    w = g.copy(); w[200:208] = a * 0.35 + 5
    assert not any("dip" in t for t, _, _ in kinds(w.astype(np.uint8))), kinds(w.astype(np.uint8))
    # (3차) 하드 컷(카메라 프레이밍 바꾸기): 말하는 사람 정도의 작은 움직임(d≈1.2) 뒤 한 프레임에 다른 화면으로 바뀌고 그대로
    # -> pop 아님 (12-21-07 1:00.90·6:33.03 실측 오탐). 같은 잡음 위 진짜 확대 pop 은 그대로 잡혀야 한다
    rng = np.random.default_rng(3)
    jit = rng.uniform(-2.2, 2.2, g.shape).astype(np.float32)
    h = g + jit; h[150:] = b + jit[150:]
    assert not any("pop" in t for t, _, _ in kinds(np.clip(h, 0, 255).astype(np.uint8))), kinds(np.clip(h, 0, 255).astype(np.uint8))
    x = g.copy()
    for k in range(1, 13):
        al = 0.8 * (k / 12) ** 2
        x[100 + k] = a * (1 - al) + b * al
    x = x + jit
    assert any("pop" in t for t, _, _ in kinds(np.clip(x, 0, 255).astype(np.uint8))), kinds(np.clip(x, 0, 255).astype(np.uint8))
    print("ok")

if __name__ == "__main__":
    main()
