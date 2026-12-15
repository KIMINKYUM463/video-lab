> 이 문서는: 공개 저장소(v0.7.1)를 다른 PC 처럼 새로 받아 docs/OTHER_PC.md 를 처음부터 따라 해 본 결과와, 0.8.0 에 넣기 전에 고칠 것. 다음 배포 전에 본다.

## 방법과 한계
- 2026-12-16, 이 PC(Windows 11, PowerShell 5.1, Python 3.13, ffmpeg 있음)에서 `git clone https://github.com/KIMINKYUM463/video-lab` → `git checkout v0.7.1`. 작업 폴더 D:\video-lab-work\night1216\release-manager\repo (읽기용, push 안 함).
- scripts/update.ps1 은 `$HOME` 을 가짜 홈(release-manager\fakehome)으로, pip 줄을 건너뛰도록 바꾼 사본(scripts/update_test.ps1)으로 실행했다. 실제 ~/.claude 는 건드리지 않았다.
- 한계: 다른 PC 가 아니라 연구 PC 라 Git·Python·ffmpeg 가 이미 있다. pip 설치(requirements.txt)와 GPU 없는 환경, OneDrive 바탕화면 PC, 실제 Claude Code 허용 목록 동작은 확인하지 못했다. 1_설치.ps1 등 Downloads 파일은 읽기만 했다(실행 안 함).

## 따라 한 결과 (확인한 것)
| 단계 | 결과 | 실제 출력 |
|---|---|---|
| clone + v0.7.1 | 성공 | `git describe` = v0.7.1, VERSION = 0.7.1 |
| update.ps1 1회차 | 성공(약 19초) | "GitHub 연결 OK", "엔진 0.7.1 → 0.7.1", "썸네일 스킬 설치", `synthetic ok`, `benchmark skipped (영상 없음)`, "업데이트·검증 완료" |
| 스킬 설치 | 성공 | fakehome\.claude\skills\youtube-hook-formula 에 SKILL.md, references, scripts |
| update.ps1 2회차 | 실패(의도와 다른 중단) | "중단: 로컬 수정이 있음" — 1회차의 `lab.py env` 가 추적 중인 workers/DESKTOP-37OLVVQ.json 을 바꿔서 |
| 편집 규칙 4번이 가리키는 파일 | 전부 있음 | check_video.py, plan_effects.py, install_effects.py, THUMBNAIL.md, EFFECTS.md, PLAN_EFFECTS.md, 2026-12-09_proof_footage.md, presets/*.json |
| check_video.py (12초 합성 영상) | 성공(약 13초) | 판정 통과·문제 0건, `_검수.md` 와 `_mastered.mp4`(-21.8 → -14.0 LUFS) 생성 |
| 문서 링크(README, docs/*.md 의 상대 링크) | 깨진 것 없음 | 스크립트로 전부 존재 확인 |
| v0.7.1 에 없는 것을 가리키는지 | 없음 | OTHER_PC·README·THUMBNAIL 이 적은 경로 전부 존재 |
| plan_effects.py --help | 성공 | 사용법 출력 |
| install_effects.py --help | 이상 | `--help` 를 폴더 경로로 읽고 "편집 프로그램 폴더가 아닙니다" 출력(해롭지 않음, 인자 처리 없음) |

## 찾은 문제
### 고쳤다 (사본: release-manager\fixed\ — 메인 세션이 옮길 것)
1. update.ps1 25행: `Get-Content CHANGELOG.md` 에 인코딩이 없어 PowerShell 5.1 이 BOM 없는 UTF-8 을 ANSI 로 읽는다. 실제 출력에서 한글이 깨졌다(예: `0.7.1 ??2026-12-09`). → `-Encoding UTF8` 추가, 재실행해 한글 정상 확인.
2. update.ps1 17행: git 은 실패해도 예외를 던지지 않아 `try/catch` 가 작동하지 않는다. 원격 주소를 막은 상태에서 실제로 "GitHub 연결 OK" 가 찍혔다(거짓). → `$LASTEXITCODE` 검사 추가. 같은 조건에서 "GitHub 연결 실패 → 로컬 버전 0.7.1 로 계속" 이 나옴을 확인. 로컬 변경 중단·runner.lock 중단 동작은 손대지 않았다.
3. docs/OTHER_PC.md: (a) 1_설치.ps1 은 편집 지침을 전역 ~/.claude/CLAUDE.md 에 넣는데 문서는 "편집 프로젝트의 CLAUDE.md"라고만 해서 이중으로 붙일 수 있음 → 한 줄 안내. (b) 바탕화면이 OneDrive 로 옮겨진 PC 안내와 update.ps1 이 멈추는 조건 안내 추가. (OneDrive 문제는 추정이며 다른 PC 에서 확인 못 함.)

### 0.8.0 전에 해결할 것
1. [높음] workers/<PC>.json 이 git 에 추적되는데 update.ps1 이 매번 `lab.py env` 로 바꾼다. 같은 이름의 PC(연구 PC)는 update.ps1 을 두 번째 돌리면 로컬 수정으로 멈춘다. 새 PC 는 새 파일이라 untracked 라 안 걸린다(확인: --untracked-files=no). 선택지: env 결과를 .gitignore 된 경로에 쓰거나, 배포용 workers/ 는 릴리스 때만 커밋하고 update.ps1 은 env 를 저장하지 않게. 단 "로컬 변경이 있으면 멈춤" 동작 자체는 바꾸지 않는다.
2. [높음] 공개 저장소에 개인정보가 있다(값은 적지 않음).
   - 사용자 PC 경로·Windows 사용자 이름: analyze/captions.py:134, quality-control/2026-12-04_wingsfarm-e20_qc.md:19, quality-control/2026-12-08_batch2_effects_qc2.md:65, quality-control/2026-12-08_batch2_effects_qc3.md:78, quality-control/2026-12-09_v051_batch4_qc.md:30, research/findings/2026-12-04_T0006_caption-measure.md:31, research/scripts/hook_structure.py:5, research/scripts/t21g_grid.py:4, t21g_stills.py:5, t21g_white_luma.py:5, t21g_white_slides.py:5.
   - research/thumbnail/report/title_spec.md:29, vision_spec.md:91: 다른 사용자 이름이 들어간 임시 폴더 경로.
   - git 기록의 커밋 작성자에 실제 이메일과 `PC이름\사용자이름` 이 들어 있다(`git log --format='%an %ae'`). 파일을 고쳐도 기록에는 남는다. 지우려면 기록을 다시 써야 하므로 사용자 결정 필요.
   - workers/DESKTOP-37OLVVQ.json: PC 이름(경로는 없음).
   - 비밀 키(Gemini·GitHub·OpenAI 형식)·이메일 주소 본문: 파일 내용 검색에서 못 찾음. .env 는 추적되지 않음. 단 이 검색은 정규식 몇 개라 완전하지 않다.
3. [중간] 허용 목록 보안(1_설치.ps1): `Bash(powershell ... *video-lab*update.ps1*)` 와 `python *video-lab*check_video.py*` 는 와일드카드가 넓고, update.ps1 이 GitHub 에서 받은 코드를 묻지 않고 실행한다. 저장소 계정이 탈취되면 모든 편집 PC 에서 코드가 실행된다. 사용자가 이 위험을 알고 있는지 확인하고, 가능하면 경로를 `$HOME\Desktop\video-lab\scripts\update.ps1` 로 고정.
4. [중간] 같은 지침 블록이 세 곳에서 다르다: docs/OTHER_PC.md 3번(2단계), Downloads\video-lab_다른PC\2_CLAUDE_md에_붙여넣기.txt(3단계 + 권한 문구), 편집지침.md(2단계). 하나를 원본으로 정하고 나머지는 거기서 만들 것. 현재 사용자의 전역 CLAUDE.md 는 2단계 버전이다.
5. [중간] 1_설치.ps1: 오른쪽 클릭 실행이면 창이 바로 닫혀 오류 메시지를 못 본다(끝에 대기 필요). Python "3.11 이상"을 검사하지 않고 존재만 본다. update.ps1 종료코드를 보지 않아 실패해도 "설치 끝"(녹색)을 출력한다. settings.json 이 비어 있거나 주석이 있으면 ConvertFrom-Json 에서 멈춘다(추정, 실행 안 함).
6. [낮음] CHANGELOG.md: "이 문서는" 줄이 맨 위가 아니라 0.7.1 항목 아래(8행)에 있다(0.7.1 항목이 그 위에 끼어들어감). 내 파일이 아니라 고치지 않았다.
7. [낮음] requirements.txt 의 faster-whisper 는 편집 PC(GPU 없음)에서 무겁고 check_video.py 에는 필요 없어 보인다. 실제 설치는 안 해 봐서 확인 못 함.
8. [낮음] README·OTHER_PC 에 분석 일정 같은 낡은 숫자는 발견하지 못했다. CLAUDE.md 의 "1시간마다 회당 10편"은 CHANGELOG 0.7.0 과 일치.
