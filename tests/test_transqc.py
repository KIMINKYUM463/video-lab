"""transqc 합성 테스트: 검은 프레임, 확대 뒤 한 프레임 튐, 디졸브 어두운 판이 각각 후보로 나와야 하고 정지 화면엔 후보가 없어야 한다.
(4차) 원본 대조 source_check: 가짜 편집 job(concat.txt·props.json·catalog.json)과 가짜 원본 디코더로 원본 유래 dip -> tier S,
편집이 만든 카드 번쩍 -> 그대로, 원본 검은 프레임 -> tier 유지·origin source, 컷이 낀 후보 -> edit, 매핑 없음 -> None.
TRANSQC_LAB 환경 변수로 다른 transqc.py 폴더를 시험할 수 있다(이전 코드 실패 확인용)."""
import sys
from pathlib import Path
import numpy as np
import json, os, tempfile
sys.path.insert(0, os.environ.get("TRANSQC_LAB") or str(Path(__file__).resolve().parent.parent / "analyze"))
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
    test_source()
    print("ok")

def fake_job(root, clips, events=(), n=300):
    """root/시스템/{catalog.json, jobs/J/{concat.txt, build/body/props.json}} 를 만들고 job 경로를 돌려준다."""
    sysd = root / "시스템"; job = sysd / "jobs" / "J"; (job / "build" / "body").mkdir(parents=True)
    (sysd / "catalog.json").write_text(json.dumps([dict(key="src_a", path="a.mp4"), dict(key="src_b", path="b.mp4")]), encoding="utf-8")
    (job / "concat.txt").write_text("file 'X/render/body.mp4'\n", encoding="utf-8")
    (job / "build" / "body" / "props.json").write_text(json.dumps(dict(durationInFrames=n, clips=clips, events=list(events), crops=[], cams=[])), encoding="utf-8")
    return job

def test_source():
    rng = np.random.default_rng(5)
    a = rng.integers(150, 230, (108, 192)).astype(np.float32); b = rng.integers(150, 230, (108, 192)).astype(np.float32)
    src = {"a.mp4": np.repeat(a[None], 300, 0), "b.mp4": np.repeat(b[None], 300, 0)}
    src["a.mp4"][150:158] = 60          # 원본 a: 150~157 어두운 판(원본 강의 장면 전환)
    src["a.mp4"][250:254] = 5           # 원본 a: 250~253 검은 프레임
    srcu = {k: np.clip(v, 0, 255).astype(np.uint8) for k, v in src.items()}
    dec = lambda p, t0, t1: srcu[Path(p).name][int(round(max(t0, 0) * 30)): int(round(t1 * 30))]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # ① 원본을 그대로 이어 재생: dip 은 원본 유래 -> S, 검은 프레임은 원본 유래여도 A 유지
        job = fake_job(root / "1", [dict(src="src_a.mp4", srcStart=0.0, start=0.0, dur=10.0)])
        g = srcu["a.mp4"].copy()
        res = transqc.detect(g); transqc.source_check(res, g, job, dec=dec)
        dip = [r for r in res if "dip" in r["types"]]; blk = [r for r in res if "black" in r["types"]]
        assert dip and dip[0]["tier"] == "S" and dip[0]["origin"] == "source" and dip[0]["tier0"] == "A", dip
        assert blk and blk[0]["tier"] == "A" and blk[0]["origin"] == "source", blk
        # ② 편집이 만든 번쩍: 원본엔 없는 카드(b)가 dip 바로 앞 9프레임 떴다 사라짐 -> 원본에 없는 변화가 있어 tier 유지
        job = fake_job(root / "2", [dict(src="src_a.mp4", srcStart=0.0, start=0.0, dur=10.0)])
        g2 = g.copy(); g2[136:145] = srcu["b.mp4"][0]
        res = transqc.detect(g2); transqc.source_check(res, g2, job, dec=dec)
        near = [r for r in res if r["f0"] <= 158 and r["f1"] >= 136]
        assert near and all(r["tier"] != "S" and r["origin"] == "edit" for r in near), near
        # ③ 편집 컷이 낀 어두운 판: 원본 a 0~4.9초 + 원본 a 5.0초부터(원본 150 dip 이 컷 직후 완성본 147 부근) -> edit, 등급 유지
        job = fake_job(root / "3", [dict(src="src_a.mp4", srcStart=0.0, start=0.0, dur=4.9), dict(src="src_a.mp4", srcStart=5.0, start=4.9, dur=5.1)])
        g3 = np.concatenate([srcu["a.mp4"][:147], srcu["a.mp4"][150:]])
        res = transqc.detect(g3); transqc.source_check(res, g3, job, dec=dec)
        d3 = [r for r in res if "dip" in r["types"]]
        assert d3 and d3[0]["tier"] == "A" and d3[0]["origin"] == "edit", d3
        # ④ 원본 매핑 없음(클립 없음 = 효과 전용 화면) -> origin None, 등급 그대로
        job = fake_job(root / "4", [])
        res = transqc.detect(g); transqc.source_check(res, g, job, dec=dec)
        assert all(r["tier"] in ("A", "A2", "B", "C") and r.get("origin") is None for r in res), res

if __name__ == "__main__":
    main()
