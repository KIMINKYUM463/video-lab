# lab — AI 영상 편집 연구소

최상급 편집자의 기술을 측정·구현·검증해 쌓고, 4대 PC가 같은 안정 버전을 쓰게 하는 연구개발 저장소.
작업 규칙과 구조는 [CLAUDE.md](CLAUDE.md), 지침 원문은 [docs/MASTER_RESEARCH_GUIDELINES.md](docs/MASTER_RESEARCH_GUIDELINES.md).

## 빠른 사용
```
python analyze/vlab.py all <영상.mp4>      # 영상 측정 → ../lab-work/<이름>/  (cutqc.md 가 검수 후보 목록)
python automation/lab.py status            # 연구 현황
python automation/lab.py run               # 자율 연구 시작 (Claude Code CLI 필요)
python automation/lab.py stop              # 멈춤
```
다른 PC: [docs/OTHER_PC.md](docs/OTHER_PC.md) — 설치, 편집 후 검수(`scripts/check_video.py`), 편집 Claude 지시문

필요 환경: Python 3.11+, ffmpeg, (선택) NVIDIA GPU — 없으면 전사가 CPU로 느리게 돈다.
