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

## 문서 안내
| 문서 | 무엇인가 | 언제 보나 |
|---|---|---|
| CLAUDE.md | 이 폴더에서 일하는 Claude 의 작업 규칙 | Claude 가 매 세션 자동으로 읽음 |
| docs/OTHER_PC.md | 다른 PC 설치·업데이트 방법 + 편집 Claude 에 붙일 지침 | 다른 PC 설정할 때 |
| docs/EFFECTS.md | 화면 효과 목록과 사용 규칙 | 효과 넣을 때 |
| docs/PLAN_EFFECTS.md | 효과 자동 배치 도구와 밀도·간격·효과음 규칙 | 자동 배치할 때 |
| docs/REFERENCE_POLICY.md | 레퍼런스 영상 다운로드·분석 정책 | 영상 받기 전 |
| docs/MASTER_RESEARCH_GUIDELINES.md | 사용자 원본 지침 | 방향이 헷갈릴 때 |
| CHANGELOG.md | 버전별 변경 기록 | 새 버전 받을 때 |
| PROGRESS.md / TASKS.md | 진행 요약 / 과제 목록(자동 생성) | 상태 확인 |
| research/findings/ | 연구 결과 문서(날짜_주제.md) | 근거 찾을 때 |
| research/daily/ | 매일 자동 분석 결과 | 새 기술 후보 볼 때 |
| quality-control/ | 독립 검수 보고서 | 결과물 판정 근거 |
