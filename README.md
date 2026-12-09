# video-lab — AI 영상 편집 연구소

> 이 문서는: 이 저장소가 무엇이고, 무엇이 들어 있고, 어떻게 쓰는지 처음 보는 사람을 위한 안내.

유튜브 인터뷰·강의 영상의 **편집 기술을 측정해서 규칙과 도구로 만드는** 연구 저장소입니다.
잘 만든 레퍼런스 영상을 컷·자막·음량·그래픽 단위로 재고, 그 결과로 편집 규칙을 정하고,
실제 편집 프로그램에 넣을 화면 효과와 자동 검수 도구를 만든 뒤, 독립 검수를 통과한 것만 버전으로 내보냅니다.

AI윙스랩 등 AI 부업·수익화 인터뷰 채널의 편집을 위해 만들었습니다. 연구 대부분은 Claude Code(AI 에이전트)가 하고, 사람은 방향과 승인을 맡습니다.

## 무엇이 들어 있나
| 폴더 | 내용 |
|---|---|
| `analyze/` | 영상 측정 도구. 컷·장면 변화, 단어 타임스탬프(Whisper), 자막 위치·색, 음량 (`vlab.py`, `subs.py`) |
| `scripts/` | 쓰는 도구. 완성 영상 자동 검수(`check_video.py`), 효과 자동 배치(`plan_effects.py`), 효과 설치(`install_effects.py`), 업데이트(`update.ps1`) |
| `effects/` | AI윙스 편집 프로그램(Remotion)에 넣는 화면 효과 패치. **편집 프로그램 본체는 이 저장소에 없습니다** |
| `presets/` | 측정으로 정한 규칙 값: 그래픽 밀도·카드 간격(`density.json`), 효과음 크기(`sfx_rules.json`) |
| `research/findings/` | 연구 결과 문서 (`날짜_주제.md`). 숫자와 표본 수, 한계를 함께 적습니다 |
| `research/daily/` | 매일 자동 분석에서 찾은 편집 기술 후보 |
| `knowledge/` | 기술 카드(JSON)와 판단 규칙. 상태가 "검수 완료"인 것만 실제 편집에 씁니다 |
| `quality-control/` | 독립 검수 보고서. 결과물이 통과했는지의 근거 |
| `automation/` | 자동 분석(`daily.py`), 과제 관리(`lab.py`), 연구소 대시보드 |
| `.claude/agents/` | 연구를 나눠 맡는 AI 직원 정의 (컷 편집, 자막, 음향, 검수 등) |

## 지금까지 알아낸 것 (요약)
- 잘 되는 인터뷰는 **그래픽을 적게** 쓰고, 대신 **실제로 찍은 증거 화면**(수익 화면, 폰 클로즈업, 손 실연)을 넣는다.
- 그래픽 카드는 30초마다 화면의 50% 이하, 카드 사이에 사람만 나오는 구간 1.5초 이상.
- 효과음은 강조 그래픽에만, 목소리보다 8~12dB 작게.
- 레퍼런스 자막: 글자 높이 화면의 약 5.7%, 1줄 위주, 흰색 89%.
- 자세한 수치와 한계는 [research/findings/](research/findings/)에 있습니다. 대부분 **조회수와의 상관**이고, 인과는 시청 지속률 데이터로 아직 확인하지 않았습니다.

## 쓰는 법
필요: Python 3.11+, ffmpeg(PATH), Git. NVIDIA GPU는 선택(없으면 음성 인식이 느림).

```powershell
git clone https://github.com/KIMINKYUM463/video-lab.git
cd video-lab
powershell -ExecutionPolicy Bypass -File scripts/update.ps1   # 최신 안정 버전(v* 태그)으로 맞추고 설치·자기검사
```

완성 영상 자동 검수(말끝 잘림 후보, 소리 튐, 긴 정지 화면, 깜빡임, 짧은 샷, 음량):
```powershell
python scripts/check_video.py "완성영상.mp4"   # → 완성영상_검수.md, 필요하면 음량 보정 사본
```

영상 측정:
```powershell
python analyze/vlab.py all "영상.mp4"         # → ../lab-work/<이름>/ 에 측정 결과
```

**편집할 때마다** GitHub(`update.ps1`)와 [Google Drive 폴더](https://drive.google.com/drive/folders/153ghKzMyx8Xzaec5aw1cNdaUdXmpk3Fn?usp=sharing)에 업데이트가 있는지 먼저 확인하고, 있으면 반영한 뒤 진행합니다.
편집 PC에서 Claude Code에게 줄 지침은 [docs/OTHER_PC.md](docs/OTHER_PC.md)에 있습니다.
Gemini 화면 분석을 쓰려면 `.env` 파일에 `GEMINI_API_KEY=...`를 넣으세요(저장소에는 올라가지 않음).

## 문서 안내
| 문서 | 무엇인가 | 언제 보나 |
|---|---|---|
| [docs/OTHER_PC.md](docs/OTHER_PC.md) | 설치·업데이트 방법과 편집 Claude 에 붙일 지침 | 처음 설정할 때 |
| [docs/EFFECTS.md](docs/EFFECTS.md) | 화면 효과 목록과 사용 규칙 | 효과 넣을 때 |
| [docs/PLAN_EFFECTS.md](docs/PLAN_EFFECTS.md) | 효과 자동 배치 도구와 밀도·간격·효과음 규칙 | 자동 배치할 때 |
| [docs/THUMBNAIL.md](docs/THUMBNAIL.md) | 썸네일·제목 후킹 공식(약 830채널·13만 영상 분석) 요약과 원본·Drive 위치 | 썸네일·제목 만들 때 |
| [docs/REFERENCE_POLICY.md](docs/REFERENCE_POLICY.md) | 레퍼런스 영상 다운로드·분석 정책 | 영상 받기 전 |
| [docs/MASTER_RESEARCH_GUIDELINES.md](docs/MASTER_RESEARCH_GUIDELINES.md) | 이 연구소를 만든 원본 지침 | 방향이 헷갈릴 때 |
| [CHANGELOG.md](CHANGELOG.md) | 버전별 변경 기록 | 새 버전 받을 때 |
| [CLAUDE.md](CLAUDE.md) | 이 저장소에서 일하는 Claude 의 작업 규칙 | Claude 가 자동으로 읽음 |
| PROGRESS.md / TASKS.md | 진행 요약 / 과제 목록(자동 생성) | 상태 확인 |

## 알아 둘 것
- **레퍼런스 영상 자체는 들어 있지 않습니다.** 분석용으로 받은 영상은 측정 뒤 지우고, 측정 숫자와 짧은 설명만 남깁니다. 다른 채널의 화면을 그대로 쓰지 않고 연출 방식만 참고합니다.
- **효과음·폰트 등 소리·이미지 파일도 들어 있지 않습니다.** 효과음 측정표(`presets/sfx_library.json`)는 파일 이름과 측정값뿐입니다.
- 화면 효과 패치는 AI윙스 편집 프로그램 전용이라, 그 프로그램 없이는 설치되지 않습니다.
- 라이선스를 따로 정하지 않았습니다. 코드를 가져다 쓰려면 저장소 주인에게 먼저 물어 주세요.
