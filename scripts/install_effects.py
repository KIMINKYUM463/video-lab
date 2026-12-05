"""AI윙스 편집 프로그램에 화면 효과 4개를 넣는다 (사용법: docs/EFFECTS.md). 원본은 Wings.tsx.bak 으로 남긴다.

python scripts/install_effects.py "<ai-wings-interview-edit 폴더>"
"""
import os, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
root = Path(sys.argv[1]).resolve()
wings = root / "editor/src/wings/Wings.tsx"
if not wings.exists():
    sys.exit(f"편집 프로그램 폴더가 아닙니다 (editor/src/wings/Wings.tsx 없음): {root}")
if "bigtype: BigType" in wings.read_text(encoding="utf-8"):
    sys.exit("이미 설치되어 있습니다.")
patch = Path(__file__).resolve().parents[1] / "effects/wings-effects.patch"
# 상위 폴더가 git 저장소면 git apply 가 파일을 조용히 건너뛴다 → 저장소 탐색을 막는다
env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(root.parent)}
shutil.copy2(wings, wings.with_suffix(".tsx.bak"))
r = subprocess.run(["git", "apply", "--ignore-whitespace", str(patch)], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
if r.returncode or "bigtype: BigType" not in wings.read_text(encoding="utf-8"):
    shutil.copy2(wings.with_suffix(".tsx.bak"), wings)
    sys.exit(f"이 프로그램은 버전이 달라 자동으로 넣지 못했습니다 (파일은 원래대로 둠). 편집 Claude 에게 {patch} 를 보고 직접 합치게 하세요.\n{r.stderr[:300]}")
print("설치 완료: 거대 글씨, 로고 범퍼, 종이 질문 카드, 수익 표")
