"""AI윙스 편집 프로그램에 화면 효과 24개를 넣는다 (사용법: docs/EFFECTS.md). 원본은 Wings.tsx.bak·render_wings.mjs.bak 으로 남긴다.

python scripts/install_effects.py "<ai-wings-interview-edit 폴더>"
"""
import os, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
root = Path(sys.argv[1]).resolve()
wings = root / "editor/src/wings/Wings.tsx"
render = root / "editor/render_wings.mjs"  # v0.6.0 부터 패치에 포함: 렌더마다 전용 Temp (다른 렌더의 영상 캐시를 지우던 문제)
FILES = [wings, render]
if not all(f.exists() for f in FILES):
    sys.exit(f"편집 프로그램 폴더가 아닙니다 (editor/src/wings/Wings.tsx·editor/render_wings.mjs 없음): {root}")
before = {f: f.read_bytes() for f in FILES}  # 실패하면 이 상태로 되돌린다
now = before[wings].decode("utf-8")
bak = lambda f: f.with_name(f.name + ".bak")
DONE = "{sp ? null : redacts}"  # 이번 버전(v0.6.0, T0074 가림 층 수정 포함)에만 있는 줄. 그 이전 설치본은 아래에서 .bak 으로 되돌린 뒤 다시 넣는다
if DONE in now:
    sys.exit("이미 설치되어 있습니다.")
if "bigtype: BigType" in now:  # 예전(v0.3.0~v0.5.1) 효과가 깔린 상태 → 원본(.bak)으로 되돌린 뒤 새 패치를 넣는다
    if not bak(wings).exists():
        sys.exit(f"예전 효과가 설치돼 있는데 원본 백업({bak(wings).name})이 없어 올릴 수 없습니다. 편집 Claude 에게 패치를 직접 합치게 하세요.")
    for f in FILES:
        if bak(f).exists():  # v0.5.1 이하는 render_wings.mjs 를 안 건드렸으므로 그 .bak 은 없다 (지금 파일이 원본)
            shutil.copy2(bak(f), f)
patch = Path(__file__).resolve().parents[1] / "effects/wings-effects.patch"
# 상위 폴더가 git 저장소면 git apply 가 파일을 조용히 건너뛴다 → 저장소 탐색을 막는다
env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(root.parent)}
made = [f for f in FILES if not bak(f).exists()]  # 실패하면 지울 새 백업
for f in made:
    shutil.copy2(f, bak(f))
r = subprocess.run(["git", "apply", "--ignore-whitespace", str(patch)], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
if r.returncode or DONE not in wings.read_text(encoding="utf-8"):
    for f, b in before.items():
        f.write_bytes(b)
    for f in made:
        bak(f).unlink()
    sys.exit(f"이 프로그램은 버전이 달라 자동으로 넣지 못했습니다 (파일은 원래대로 둠). 편집 Claude 에게 {patch} 를 보고 직접 합치게 하세요.\n{r.stderr[:300]}")
print("설치 완료: 거대 글씨, 로고 범퍼, 종이 질문 카드, 수익 표, 체크리스트, 카드 쌓기, 이름 카드, 단계 바, 진행자 자막 색, 종이 캔버스, 형광펜, 배경 따라 자막 색, 로고 팝업, 컷 전환, 제목 카드, 빨간 X, 흐림 채움, 화면 분할, 시간 콜아웃, 지금 질문 바, 괄호 코멘트, 로고 밑 태그, 개인정보 가림, 성과 고지")
