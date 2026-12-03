# AI 영상 편집 연구소 (lab/)

이 폴더는 "최상급 전문 편집자 수준의 편집 기술을 측정·구현·검증해 쌓아 가는" 연구개발 저장소다.
전체 지침 원문: `docs/MASTER_RESEARCH_GUIDELINES.md` (최상위 규칙. 충돌하면 그쪽이 이긴다).

## 적용 대상 채널 (사용자 지정, 2026-12-04)
- 윙스팜 — 설명형(TTS 내레이션 + Remotion explainer).
- AI윙스랩, AI롱폼연구소 — **인터뷰 채널**. 실사 대담 영상의 컷 편집(말끝·호흡·반복 발언)·자막·화자 전환·B-roll이 핵심.
- 연구 결과는 특정 채널이 아니라 이 두 유형(설명형·인터뷰형)에 모두 쓸 수 있는 범용 기술로 만든다. 채널별 폰트·색은 presets/channels/ 로 분리.

## GitHub 공유의 목적
이 PC에서 연구·검증한 기술(코드·규칙·프리셋·에이전트·지침)을 다른 3대가 받아 편집할 때 참고·사용하게 하는 것. 영상 파일은 올리지 않는다.

## 새 세션이 할 일 (재개 지시문)
1. 이 파일 → `PROGRESS.md` → `TASKS.md` 를 읽는다. (`python automation/lab.py status` 로 수치 확인)
2. 진행 중(in_progress) 과제부터, 없으면 우선순위 높은 todo 부터 이어서 한다. 완료된 연구는 반복하지 않는다.
3. 계획 설명으로 끝내지 않는다. 실제로 측정·구현·렌더·검수하고 결과 파일을 남긴다.
4. 끝내기 전에 `lab.py task-set` 으로 상태·결과물·다음 할 일을 기록하고 `PROGRESS.md` 최근 기록에 한 줄 쓴다.

## 이 저장소의 자리
- 상위 폴더 `shorts-templates/` 의 기존 편집 시스템은 **재사용 대상이며 지우거나 갈아엎지 않는다**:
  - `../explainer/` — Remotion 16:9 설명 영상 엔진 (plan.json → MP4, 장면 15종, TTS·SFX·BGM).
  - `~/.claude/skills/shopping-shorts/` — 쇼츠 엔진 (`shorts.py`, `ss_*.py`, venv `~/.shopping-shorts/venv`).
  - `../explainer/benchmark/hwanggeumnongbu/` — 기존 채널 벤치마크(자막 기반, 프레임 분석 아님).
- 검증된 기술은 위 엔진에 반영하거나 `engine/` 공통 모듈로 옮긴다. 연구 중 코드는 안정 버전과 분리한다(아래 버전 규칙).

## 디렉터리
| 경로 | 내용 |
|---|---|
| `analyze/vlab.py` | 측정 도구: probe · frames(전 프레임 변화량·하드 변화·연속 프레임 시트) · audio(LUFS·TP·무음·끊김·onset) · words(faster-whisper 단어 타임스탬프, GPU) · cutqc |
| `automation/lab.py` | 연구 관리: 과제 DB, 기술 DB 검증, 환경 검사, 일일 보고서, 자율 실행 루프 |
| `automation/tasks.json` | 과제 DB (원본). `TASKS.md` 는 자동 생성본 |
| `knowledge/techniques/*.json` | 편집 기술 DB (기술 1개 = 파일 1개). 템플릿 `knowledge/TEMPLATE.json` |
| `knowledge/rules.md` | 편집 판단 규칙 (근거가 있는 것만) |
| `research/` | 레퍼런스·측정 결과 기록 (사람이 읽는 보고서) |
| `quality-control/` | 영상별 검수 결과 |
| `.claude/agents/` | 전문 서브에이전트 |
| `workers/<PC이름>.json` | PC별 환경 검사 결과 (`lab.py env`) |
| `../lab-work/` | **git 밖** 대용량 작업 공간: 프레임 CSV, 시트 PNG, 레퍼런스 영상, 렌더 결과 |

## 연구 원칙 (요약 — 원문 PART 2, 4, 12)
- 측정값 / 추정값 / 확인 불가를 항상 나눠 적는다. 의도 해석은 "가설"로 표시한다.
- 영상 분석은 도구로 전 프레임·전 구간을 먼저 측정하고, 변화가 있는 구간만 연속 프레임(`sheets/`)으로 눈으로 본다. 일부 스크린샷만 보고 전체를 분석했다고 쓰지 않는다.
- 측정 도구도 의심한다: 새 콘텐츠 유형에 쓰기 전 정답이 있는 영상(합성 영상, 우리가 렌더한 plan)으로 정확도를 재고 `tests/`에 남긴다.
  실제 사례: 흰 배경 설명 영상에서 장면 전환 diff가 3~15라 고정 문턱 18이면 31개 중 1개만 잡혔다 → 스파이크 비율 방식으로 30/31.
- 효과는 이유가 있을 때만. "효과를 안 쓰는 판단"도 기록한다. 기계적 주기 줌·일괄 효과 금지.
- 자기 평가로 완료하지 않는다. 결과물은 `qc-inspector` 에이전트(또는 별도 세션)가 실제 렌더 파일을 측정해 확인한다.
- 기술 DB 상태는 증거가 있어야 올라간다 (`lab.py tech-check` 가 강제: 구현 완료=코드, 검수 완료=코드+테스트+검수 리포트).
- 원본 영상은 읽기만. 출력은 `../lab-work/` 또는 각 엔진의 out/.

## 승인 없이 하지 않는 것 (원문 §60)
유료 API·외부 서비스 가입·계정/인증 변경·중요 파일 삭제·보안 설정 변경·민감정보 외부 전송·검증 안 된 코드의 안정 버전 반영·GitHub 원격 push.
이런 일이 필요하면 과제를 `blocked` 로 두고 `blocked_reason` 에 무엇을 승인받아야 하는지 쓴다.
레퍼런스 영상 다운로드는 `docs/REFERENCE_POLICY.md` 를 따른다.

## 버전 규칙
- `main` = 연구 브랜치. `VERSION` + `CHANGELOG.md` 갱신 후 `vX.Y.Z` 태그 = 안정 버전.
- 다른 PC는 `scripts/update.ps1` 로 최신 `v*` 태그만 받는다 (로컬 변경이 있으면 멈춤, 진행 중 작업 엔진 교체 안 함).
- 롤백: `scripts/update.ps1 -Version v0.1.0`.

## 명령 모음
```
python analyze/vlab.py all <영상>          # 측정 전부 → ../lab-work/<영상이름>/
python tests/test_vlab.py                  # 측정 도구 자기검증 + 실제 영상 벤치마크
python automation/lab.py status | tasks | tech-check | env | report
python automation/lab.py run [--once]      # 자율 연구 (claude CLI 필요)
python automation/lab.py pause | resume | stop
```
