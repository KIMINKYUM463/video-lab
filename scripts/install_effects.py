"""AI윙스 편집 프로그램에 화면 효과 77개를 넣는다 (사용법: docs/EFFECTS.md. 새 파일 38개: DT·Evidence·Score·Count·Guide·Myth·Keys·Note·Bars·Width·Burst·Tag·Recall·Growth·Inset·Lookup·Scan·Teaser·Cycle·Rank·Pile·ToolMap·Level·Tier·Income·Lens·Click·FactCheck·Face·Slide·Pick·Msg·Notify·Frame·Wipe·Laugh·Preview.tsx, fit.ts). 원본은 Wings.tsx.bak·render_wings.mjs.bak 으로 남긴다.

python scripts/install_effects.py "<ai-wings-interview-edit 폴더>"              설치 (v0.3.0~v0.8.0·47·53·58·63·68·71·74개판 설치본도 같은 명령으로 올라간다)
python scripts/install_effects.py "<ai-wings-interview-edit 폴더>" --uninstall  효과를 넣기 전 원본으로 되돌리기

사용자가 직접 고친 파일은 덮어쓰지 않는다: 우리가 설치한 그대로(아래 해시)일 때만 되돌리거나 올리고, 아니면 아무것도 바꾸지 않고 멈춘다.
"""
import hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

WINGS, RENDER = "editor/src/wings/Wings.tsx", "editor/render_wings.mjs"
EFFECTS = Path(__file__).resolve().parents[1] / "effects"
NEW = {f"editor/src/wings/{n}": EFFECTS / "wings" / n for n in ("DT.tsx", "Evidence.tsx", "Score.tsx", "Count.tsx", "Guide.tsx", "Myth.tsx", "Keys.tsx", "Note.tsx", "Bars.tsx", "Width.tsx", "Burst.tsx", "Tag.tsx", "Recall.tsx", "Growth.tsx", "Inset.tsx", "Lookup.tsx", "Scan.tsx", "Teaser.tsx", "Cycle.tsx", "Rank.tsx", "Pile.tsx", "ToolMap.tsx", "Level.tsx", "Tier.tsx", "Income.tsx", "Lens.tsx", "Click.tsx", "FactCheck.tsx", "Face.tsx", "Slide.tsx", "Pick.tsx", "Msg.tsx", "Notify.tsx", "Frame.tsx", "Wipe.tsx", "Laugh.tsx", "Preview.tsx", "fit.ts")}
MARK = "editor/.wings-effects.json"  # 설치한 파일의 해시. 되돌릴 때 그 뒤에 사용자가 고쳤는지 안다
DONE = ["sumtype: SumType", "numswap: NumSwap", "capture: Capture", "scorebar: ScoreBar", "myth: Myth", "countlist: CountList", "callout: Callout", "keys: Keys", "promptcard: PromptCard", "bars: Bars", "burst: Burst", "pricetag: PriceTag", "yearroll: YearRoll", "growth: Growth", "pip: Pip", "dict: Dict", "scan: Scan", "teaser: Teaser", "loop: Loop", "rank: Rank", "pile: Pile", "toolmap: ToolMap", "level: Level", "tier: Tier", "income: Income", "lens: Lens", "click: Click", "factcheck: FactCheck", "facecam: FaceCam", "slide: Slide", "pick: Pick", "msg: Msg", "notify: Notify", "frame: Frame", "wipe: Wipe", "laugh: Laugh", "preview: Preview"]
# 예전 배포판이 설치한 결과 (줄바꿈을 LF 로 맞춘 sha256). 이 목록에 없으면 사용자가 고친 것으로 보고 멈춘다
OLD = {
    WINGS: {"cb37064e051587350a784b5444cd1b441b7434c68e7a98462b0d12b807d7fdec",   # v0.3.0
            "073c7916fef1cdd30c7f40146d4336419c3f4635c8c47b6fef1d5724f3ff364c",   # v0.4.0
            "2ba68e1873b8ec9cfbe9003d8f3901d2c17f4ba51087e53b6be297de62243f96",   # v0.5.0
            "bcc39fad5019d43c8078b7220f91dad6354be5c1883d2ec9f28fb9834c8f7153",   # v0.5.1
            "d8e4570fc6186bc3be6dd5b38614342281a559c007647d313d2077a9f690e71f",   # v0.6.0~v0.7.1
            "690da86c8ab297a6af5ca2275bb408524d69211670ea3d574745f4305ce08a98",   # v0.8.0
            "f1f903b3c3ca9bfb2686c22539ec709e3422ac468898f93ba6077bb7ae4dff23",   # 47개판 (12-29 1차 등록, 미배포)
            "2fea8169d2147b88a39a82b9b539bc1674f5e4be354219d6d0b3faf826543712",   # 53개판 (12-29 2차 등록, 미배포)
            "6c6b51bbe2b749e7e2195ec21d91d4ef099e4a7d104a80dd6b23a181d4c7b6db",   # 58개판 (12-29 3차 등록, 미배포)
            "2f3deb4a1212761876ae2bca15f7904f6a19c8a34999f1adf4e66e9c3c30b35a",   # 63개판 (12-29 4차 등록, 미배포)
            "cea29264181b2979399d0faa4cef7edaf20a863a48e577583ea4ec43fca9b644",   # 68개판 (12-29 5차 등록, 미배포)
            "69b4a4cc856694c1b72ce93ed57c864eca27f8836ffecad45e6840fc74b53935",   # 71개판 (12-29 6차 등록, 미배포)
            "f64c4f359d5d59f63ca09946831bbd261121323b083d06f0def2108a6782a388"},  # 74개판 (12-29 7차 등록, 미배포)
    RENDER: {"649696a0dd8194e63363ef71fe5e8abcde11e0b62829c2997ff627dcdd4d50f2"},  # v0.6.0~v0.8.0
}
sha = lambda b: hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def stop(msg):
    sys.exit(f"{msg}\n아무 파일도 바꾸지 않았습니다.")


def commit(root, want):
    """want = {상대 경로: 새 내용 또는 None(지움)}. 중간에 실패하면 전부 처음 상태로."""
    old = {r: (root / r).read_bytes() if (root / r).exists() else None for r in want}

    def put(r, data):
        f = root / r
        if data is None:
            f.unlink(missing_ok=True)
        elif not f.exists() or f.read_bytes() != data:
            tmp = f.with_name(f.name + ".tmp-install")
            try:
                tmp.write_bytes(data)
                os.replace(tmp, f)
            finally:
                tmp.unlink(missing_ok=True)
    try:
        for r, data in want.items():
            put(r, data)
    except BaseException as e:
        bad = []
        for r, data in old.items():
            try:
                put(r, data)
            except OSError:
                bad.append(r)
        sys.exit(f"파일을 쓰다가 실패했습니다: {e}\n" + (f"되돌리지 못한 파일: {bad} — .bak 을 보고 직접 확인하세요." if bad else "모두 처음 상태로 되돌렸습니다."))


def uninstall(root):
    mark = root / MARK
    if not mark.exists():
        stop("설치 기록(editor/.wings-effects.json)이 없어 자동으로 되돌릴 수 없습니다. 예전 배포판이면 .bak 파일을 원래 이름으로 덮어쓰세요.")
    rec = json.loads(mark.read_text(encoding="utf-8"))
    edited = [r for r, h in rec.items() if not (root / r).exists() or sha((root / r).read_bytes()) != h]
    nobak = [r for r in (WINGS, RENDER) if not (root / (r + ".bak")).exists()]
    if edited or nobak:
        stop(f"설치한 뒤 고친 파일이 있거나 원본 백업이 없습니다: {edited + nobak}. 되돌리면 그 수정이 사라지므로 멈춥니다.")
    want = {r: (root / (r + ".bak")).read_bytes() for r in (WINGS, RENDER)}
    commit(root, {**want, **{r: None for r in rec if r not in want}, WINGS + ".bak": None, RENDER + ".bak": None, MARK: None})
    print("되돌렸습니다: 효과를 넣기 전 원본")


def install(root):
    now = {r: (root / r).read_bytes() for r in (WINGS, RENDER)}
    text = now[WINGS].decode("utf-8")
    if all(d in text for d in DONE):
        lost = [r for r in NEW if not (root / r).exists()]
        if lost:
            stop(f"효과가 설치돼 있는데 파일이 없습니다: {lost}. {EFFECTS / 'wings'} 에서 복사하세요.")
        # 효과 파일만 바뀐 새 판: 기록 해시 그대로인 파일만 바꾸고, 사용자가 고친 파일이 있으면 멈춘다
        mark = root / MARK
        rec = json.loads(mark.read_text(encoding="utf-8")) if mark.exists() else {}
        upd = {r: src.read_bytes() for r, src in NEW.items() if (root / r).read_bytes() != src.read_bytes()}
        mine = [r for r in upd if rec.get(r) != sha((root / r).read_bytes())]
        if mine:
            stop(f"새 판 효과 파일이 있지만 직접 고친 파일이라 덮지 않았습니다: {mine}")
        # 기록에 있는 파일은 새 판 해시로 (바꾸는 도중 강제 종료돼 파일만 새 판이고 기록이 예전 해시여도 다시 실행하면 맞춰진다)
        new = {**rec, **{r: sha(src.read_bytes()) for r, src in NEW.items() if r in rec}}
        if not upd and new == rec:
            sys.exit("이미 설치되어 있습니다.")
        commit(root, {**upd, MARK: json.dumps(new, indent=1).encode()})
        print(f"효과 파일 {len(upd)}개를 새 판으로 바꿨습니다." if upd else "설치 기록을 새 판에 맞췄습니다.")
        return
    old_install = "bigtype: BigType" in text
    base = {}
    for r, b in now.items():
        bak = root / (r + ".bak")
        ours = sha(b) in OLD[r]
        # 렌더 스크립트도 예전 설치 뒤 고쳤으면(.bak 과 다름) .bak 이름을 바꿔도 패치가 안 맞는다 → 처음부터 직접 합치게 한다
        if old_install and not ours and (r == WINGS or (bak.exists() and bak.read_bytes() != b)):
            stop(f"예전 효과가 들어 있는데 우리가 배포한 그대로가 아닙니다(직접 고친 {Path(r).name}). 자동으로 올리면 그 수정이 사라집니다. "
                 "편집 Claude 에게 docs/EFFECTS.md 의 '직접 고친 프로그램에 넣기' 대로 하게 하세요.")
        if ours:
            if not bak.exists():
                stop(f"예전 효과가 설치돼 있는데 원본 백업({bak.name})이 없어 올릴 수 없습니다.")
            base[r] = bak.read_bytes()
        else:
            if bak.exists() and bak.read_bytes() != b:
                stop(f"{bak.name} 이 지금 파일과 다릅니다. 덮어쓰면 그 백업이 사라지므로, 필요 없는지 확인하고 이름을 바꾼 뒤 다시 실행하세요.")
            base[r] = b
    # 예전에 우리가 깐 효과 파일(설치 기록 해시 그대로)은 새 판으로 바꿔도 된다(12-29 5f9a7ef 부터 기존 효과 파일도 바뀜). 기록과 다르면 사용자 파일로 보고 멈춘다
    mark = root / MARK
    rec = json.loads(mark.read_text(encoding="utf-8")) if mark.exists() else {}
    for r, src in NEW.items():
        if (root / r).exists() and (root / r).read_bytes() != src.read_bytes() and rec.get(r) != sha((root / r).read_bytes()):
            stop(f"같은 이름의 다른 파일이 이미 있습니다: {r}")
    # 임시 폴더에서 먼저 완성하고, 다 된 것만 옮긴다
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for r, b in base.items():
            (t / r).parent.mkdir(parents=True, exist_ok=True)
            (t / r).write_bytes(b)
        # 상위 폴더가 git 저장소면 git apply 가 파일을 조용히 건너뛴다 → 저장소 탐색을 막는다
        p = subprocess.run(["git", "apply", "--ignore-whitespace", str(EFFECTS / "wings-effects.patch")], cwd=t,
                           env={**os.environ, "GIT_CEILING_DIRECTORIES": str(t.parent)}, capture_output=True, text=True, encoding="utf-8", errors="replace")
        made = {r: (t / r).read_bytes() for r in base}
    if p.returncode or not all(d in made[WINGS].decode("utf-8") for d in DONE):
        stop(f"이 프로그램은 버전이 달라 자동으로 넣지 못했습니다. 편집 Claude 에게 {EFFECTS / 'wings-effects.patch'} 를 보고 직접 합치게 하세요.\n{p.stderr[:300]}")
    made |= {r: src.read_bytes() for r, src in NEW.items()}
    rec = json.dumps({r: sha(b) for r, b in made.items()}, indent=1).encode()
    # Wings.tsx 를 맨 나중에: 그 전에 강제 종료돼도 같은 명령을 다시 실행하면 이어서 된다
    commit(root, {**{r + ".bak": b for r, b in base.items()}, **{r: b for r, b in made.items() if r != WINGS}, MARK: rec, WINGS: made[WINGS]})
    print("설치 완료: 화면 효과 77개 (docs/EFFECTS.md)")


def main(args):
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    paths = [a for a in args if a != "--uninstall"]
    if len(paths) != 1 or paths[0].startswith("-"):
        sys.exit(__doc__)
    root = Path(paths[0]).resolve()
    if not all((root / r).exists() for r in (WINGS, RENDER)):
        sys.exit(f"편집 프로그램 폴더가 아닙니다 ({WINGS}·{RENDER} 없음): {root}")
    uninstall(root) if "--uninstall" in args else install(root)


if __name__ == "__main__":
    main(sys.argv[1:])
