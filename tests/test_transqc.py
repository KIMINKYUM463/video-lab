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
    print("ok")

if __name__ == "__main__":
    main()
