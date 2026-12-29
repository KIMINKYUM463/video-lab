"""설치기 시험. python tests/test_install_effects.py <효과를 넣은 적 없는 v2 ai-wings-interview-edit 폴더> [예전 설치본 폴더...]
받은 폴더는 읽기만 하고 임시 폴더에서 시험한다. 마지막 예전 설치본은 효과 파일·설치 기록(.wings-effects.json)까지 통째로 복사해 올리는 시험도 한다.
지금 판을 깐 뒤 효과 파일만 새 판이 된 경우(기록 해시 그대로 → 바꿈·기록 고침, 사용자가 고침 → 멈춤, 바꾸는 도중 강제 종료 → 다시 실행하면 끝남)도 본다."""
import importlib.util, json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
S = HERE / "scripts/install_effects.py"
spec = importlib.util.spec_from_file_location("ins", S); ins = importlib.util.module_from_spec(spec); spec.loader.exec_module(ins)
sys.stdout.reconfigure(encoding="utf-8")


def run(root, *a):
    r = subprocess.run([sys.executable, str(S), str(root), *a], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


snap = lambda root: {str(f.relative_to(root)): f.read_bytes() for f in Path(root).rglob("*") if f.is_file()}


def clone(src, dst):
    for r in (ins.WINGS, ins.RENDER, ins.WINGS + ".bak", ins.RENDER + ".bak"):
        if (Path(src) / r).exists():
            (dst / r).parent.mkdir(parents=True, exist_ok=True); (dst / r).write_bytes((Path(src) / r).read_bytes())
    return dst


orig, olds = Path(sys.argv[1]), sys.argv[2:]
with tempfile.TemporaryDirectory() as T:
    T = Path(T)
    c = clone(orig, T / "c"); o0 = snap(c)
    assert run(c)[0] == 0; done = snap(c)
    code, out = run(c); assert code and "이미 설치" in out and snap(c) == done          # 두 번째 실행
    assert run(c, "--uninstall")[0] == 0 and snap(c) == o0                               # 되돌리기 = 처음과 바이트까지 같음
    for i, old in enumerate(olds):                                                       # 예전 설치본 → 같은 결과
        d = clone(old, T / f"o{i}"); code, out = run(d); assert code == 0, (old, out)
        assert snap(d) == done, old
        assert run(d, "--uninstall")[0] == 0 and snap(d) == o0, old
    def full(dst):  # 마지막 예전 설치본 통째(효과 파일·설치 기록 포함, node_modules 빼고)
        shutil.copytree(Path(olds[-1]) / "editor", dst / "editor", ignore=shutil.ignore_patterns("node_modules")); return dst
    K = lambda r: str(Path(r))                                                                   # snap 키
    d = full(T / "full"); pre = snap(d); code, out = run(d); assert code == 0, out              # 예전 효과 파일이 바뀌었어도(기록 해시 그대로) 새 판으로 올라감
    s = snap(d); assert all(s[K(r)] == f.read_bytes() for r, f in ins.NEW.items()) and s[K(ins.WINGS)] == done[K(ins.WINGS)] and s[K(ins.RENDER)] == done[K(ins.RENDER)], out
    ours = {K(r) for r in [*ins.NEW, ins.WINGS, ins.RENDER, ins.WINGS + ".bak", ins.RENDER + ".bak", ins.MARK]}  # 되돌리면 효과 파일·백업·기록은 없어지고 나머지 파일은 그대로
    assert run(d, "--uninstall")[0] == 0 and snap(d) == {**{k: v for k, v in pre.items() if k not in ours}, **o0}, "통째 올린 뒤 되돌리기"

    def aged(dst):  # 지금 판을 깐 뒤 효과 파일만 새 판이 된 프로그램: 마지막 예전 설치본의 (지금과 다른) 효과 파일 + 그 해시를 담은 설치 기록
        d = clone(orig, dst); assert run(d)[0] == 0; rec = json.loads((d / ins.MARK).read_bytes())
        old = {r: (Path(olds[-1]) / r).read_bytes() for r, src in ins.NEW.items() if (Path(olds[-1]) / r).exists() and (Path(olds[-1]) / r).read_bytes() != src.read_bytes()}
        old = old or {next(iter(ins.NEW)): next(iter(ins.NEW.values())).read_bytes() + b"\n// older\n"}  # 예전 설치본 효과 파일이 지금과 모두 같아도 시험이 비지 않게
        for r, b in old.items(): (d / r).write_bytes(b); rec[r] = ins.sha(b)
        (d / ins.MARK).write_bytes(json.dumps(rec, indent=1).encode()); return d, old
    d, old = aged(T / "aged"); code, out = run(d)                                         # (a) 기록 해시 그대로인 예전 효과 파일 → 새 판, 기록도 새 해시 = 새로 깐 것과 바이트 같음
    assert code == 0 and f"효과 파일 {len(old)}개를 새 판으로 바꿨습니다." in out and snap(d) == done, (sorted(old), out)
    code, out = run(d); assert code and "이미 설치" in out and snap(d) == done, out
    assert run(d, "--uninstall")[0] == 0 and snap(d) == o0, "새 판으로 바꾼 뒤 되돌리기"
    d, old = aged(T / "aged2"); r = sorted(old)[-1]; (d / r).write_bytes((d / r).read_bytes() + b"\n// mine\n"); b = snap(d)  # (b) 그중 하나를 사용자가 고침 → 멈춤, 아무것도 안 바뀜
    code, out = run(d); assert code and "직접 고친" in out and Path(r).name in out and snap(d) == b, out
    d = full(T / "full2"); mine = sorted(r for r in ins.NEW if (d / r).exists())                  # 예전에 깐 효과 파일을 사용자가 고침 → 멈춤, 파일 그대로
    assert mine, "마지막 예전 설치본에 효과 파일이 없음"
    (d / mine[0]).write_bytes((d / mine[0]).read_bytes() + b"\n// mine\n"); b = snap(d); code, out = run(d); assert code and "같은 이름의 다른 파일" in out and snap(d) == b, out
    d = clone(olds[-1], T / "edit"); w = d / ins.WINGS                                   # 예전 설치본을 사용자가 고침 → 멈춤
    w.write_bytes(w.read_bytes() + "\n// 내 수정\n".encode()); b = snap(d); code, out = run(d); assert code and snap(d) == b, out
    d = clone(orig, T / "e2"); run(d); w = d / ins.WINGS                                 # 설치 뒤 고침 → 되돌리기 멈춤
    w.write_bytes(w.read_bytes() + "\n// 내 수정\n".encode()); b = snap(d); code, out = run(d, "--uninstall"); assert code and snap(d) == b
    d = clone(orig, T / "name"); (d / "editor/src/wings/DT.tsx").write_text("x"); b = snap(d); assert run(d)[0] and snap(d) == b  # 같은 이름의 다른 파일
    d = clone(orig, T / "bad"); w = d / ins.WINGS; w.write_bytes(w.read_bytes().replace(b"const EVENT", b"const EVENTS")); b = snap(d)
    code, out = run(d); assert code and "버전이 달라" in out and snap(d) == b             # 패치가 안 맞음
    d = clone(olds[-1], T / "rend"); w = d / ins.RENDER                                  # 예전 설치 뒤 렌더 스크립트를 고침 → 직접 합치기 안내
    w.write_bytes(w.read_bytes() + "\n// 내 수정\n".encode()); b = snap(d); code, out = run(d)
    assert code and "직접 고친 render_wings.mjs" in out and "직접 고친 프로그램에 넣기" in out and snap(d) == b, out
    n = len(ins.NEW) + 5                                                                 # 파일을 쓰는 도중 실패: 몇 번째에서 실패하든 처음 상태로
    real = ins.os.replace
    for k in range(n):
        for start, undo in ((orig, False), (olds[-1], False), (orig, True)):
            d = clone(start, T / f"f{k}{undo}{start == orig}")
            if undo: assert run(d)[0] == 0
            b = snap(d); calls = [0]
            def flaky(a, z):
                calls[0] += 1
                if calls[0] == k + 1: raise OSError("시험용 실패")
                return real(a, z)
            ins.os.replace = flaky
            try:
                (ins.uninstall if undo else ins.install)(d); failed = False
            except SystemExit: failed = True
            finally: ins.os.replace = real
            assert not failed or snap(d) == b, (k, start, undo)
            assert failed or calls[0] <= k
    # 강제 종료(되돌리기 코드도 못 돎): k 번째 쓰기·지우기 직전에 죽어도 다시 설치하면 같은 결과이고 되돌리기도 된다
    KILL = ("import os,sys,pathlib; sys.path.insert(0,sys.argv[1]); import install_effects as m; n=[int(sys.argv[2])]\n"
            "def k(g):\n def w(*a,**q):\n  n[0]-=1\n  if n[0]<0: os._exit(9)\n  return g(*a,**q)\n return w\n"
            "os.replace=k(os.replace)\nif '--uninstall' in sys.argv: pathlib.Path.unlink=k(pathlib.Path.unlink)\nm.main(sys.argv[3:])")
    kills = 0
    for start, undo in ((orig, []), (olds[-1], []), (orig, ["--uninstall"])):
        for k in range(99):
            d = clone(start, T / f"k{k}{len(undo)}{start == orig}")
            if undo: assert run(d)[0] == 0
            rc = subprocess.run([sys.executable, "-B", "-c", KILL, str(S.parent), str(k), str(d), *undo], capture_output=True).returncode
            if rc == 0: break
            assert rc == 9, rc
            kills += 1; code, out = run(d); assert code == 0 or "이미 설치" in out, (k, undo, out)
            for f in d.rglob("*.tmp-install"): f.unlink()
            assert snap(d) == done, (k, undo); assert run(d, "--uninstall")[0] == 0 and snap(d) == o0, (k, undo)
    assert kills > 15
    rk = 0                                                                               # (c) 새 판으로 바꾸는 도중 강제 종료 → 다시 실행하면 끝나고(기록 포함) 되돌리기도 된다
    for k in range(99):
        d, old = aged(T / f"r{k}")
        rc = subprocess.run([sys.executable, "-B", "-c", KILL, str(S.parent), str(k), str(d)], capture_output=True).returncode
        if rc == 0: break
        assert rc == 9, rc
        rk += 1; code, out = run(d)
        for f in d.rglob("*.tmp-install"): f.unlink()
        assert snap(d) == done, (k, code, out); assert run(d, "--uninstall")[0] == 0 and snap(d) == o0, k
    assert rk == len(old) + 1, rk; kills += rk
print("통과: 강제 종료", kills, "지점,", len(olds), "개 예전 설치본")
