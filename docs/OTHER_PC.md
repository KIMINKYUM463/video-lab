# 다른 컴퓨터에서 쓰기

> 이 문서는: 다른 PC(편집용)에서 연구소의 안정 버전을 받아 쓰는 방법과, 그 PC의 편집 Claude 에게 붙여 넣을 지침. 다른 PC를 처음 설정하거나 편집 지침을 바꿀 때 본다.

## 1. 처음 한 번 (PC마다)
필요: Git, Python 3.11 이상, ffmpeg (PATH 에 있어야 함). GPU 는 없어도 된다.

```powershell
cd "$HOME\Desktop"
git clone https://github.com/KIMINKYUM463/video-lab.git
cd video-lab
powershell -ExecutionPolicy Bypass -File scripts/update.ps1
```
`update.ps1` 이 최신 안정 버전(v* 태그)으로 맞추고, 라이브러리를 설치하고, 측정 도구 자기검사를 돌린다.
"자기검증 실패"가 나오면 화면 내용을 연구 PC Claude 에게 보여 줄 것.
바탕화면이 OneDrive 로 옮겨진 PC 는 `$HOME\Desktop` 이 없을 수 있다. 그러면 실제 바탕화면 폴더에 받고, 아래 편집 지침의 경로도 그에 맞게 바꾼다.
`update.ps1` 은 로컬 수정이 있거나 `automation/state/runner.lock`(진행 중 작업)이 있으면 일부러 멈춘다. 멈춘 이유가 화면에 나온다.

## 2. 편집할 때마다
1. 편집 시작 전 최신 안정 버전 받기
   ```powershell
   cd "$HOME\Desktop\video-lab"; powershell -ExecutionPolicy Bypass -File scripts/update.ps1
   ```
2. 편집이 끝난 영상 검수 + 음량 보정
   ```powershell
   python "$HOME\Desktop\video-lab\scripts\check_video.py" "완성영상.mp4"
   ```
   → 영상 옆에 `완성영상_검수.md`(문제 시각·근거·고치는 법), 필요하면 `완성영상_mastered.mp4`(음량·피크 보정 사본).
   원본은 바뀌지 않는다. 한 편(10~20분)에 1~3분.

## 3. 편집 Claude 에게 줄 지시 (편집 프로젝트의 CLAUDE.md 에 **한 번만** 붙여 넣기)
(`1_설치.ps1` 으로 설치했다면 이 블록은 전역 `~/.claude/CLAUDE.md` 에 이미 들어 있으니 또 붙이지 않는다.)
붙여 넣는 건 아래 짧은 블록 하나뿐이다. 실제 규칙은 4번(이 파일)에 있고, update.ps1 이 이 파일을 새 버전으로 바꿔 주므로
규칙이 바뀌어도 다시 붙여 넣을 필요가 없다.
```
## 편집 지침 (video-lab)
편집·썸네일·제목 작업을 시작할 때마다:
1. powershell -ExecutionPolicy Bypass -File "$HOME\Desktop\video-lab\scripts\update.ps1" 를 실행해 최신 안정 버전을 받는다.
2. "$HOME\Desktop\video-lab\docs\OTHER_PC.md" 의 "4. 편집 규칙" 을 읽고 그대로 따른다. (규칙은 그 파일이 최신이다. 이 블록과 다르면 그 파일을 따른다)
```

## 4. 편집 규칙 (update.ps1 로 자동 갱신)
- 편집할 때마다 시작 전에 반드시 두 곳을 확인하고, 업데이트된 게 있으면 반영한 뒤 진행한다:
  1. GitHub: powershell -ExecutionPolicy Bypass -File "$HOME\Desktop\video-lab\scripts\update.ps1" (새 안정 버전이 있으면 받는다. 바뀐 내용은 video-lab\CHANGELOG.md 맨 위)
  2. Google Drive: https://drive.google.com/drive/folders/153ghKzMyx8Xzaec5aw1cNdaUdXmpk3Fn?usp=sharing 를 열어, 파일 수정 시각이 video-lab\docs\THUMBNAIL.md 의 "사본 기준일"보다 새 것이 있는지 본다. 있으면 받아서 그 내용(특히 스킬 youtube-hook-formula)을 이번 작업에 쓴다.
- 썸네일·제목을 만들 때는 video-lab\docs\THUMBNAIL.md 규칙을 따른다(썸네일: 숫자·금액, "공개" 프레임과 실제 화면, 궁금증 남기기, 큰 글자 / 제목: 기간·구체성·명확성).
- 렌더가 끝나면 반드시: python "$HOME\Desktop\video-lab\scripts\check_video.py" "<완성영상>"
  - AI윙스 편집처럼 work/build 폴더가 있으면 뒤에 `--build work/build/hook work/build/intro work/build/outro --words` 을 붙인다: 진짜 편집점 문제와 원래 말 시작을 구분하고 효과 시각도 검사한다. 없으면 빼고 돌린다.
- 만들어진 <완성영상>_검수.md 를 읽고:
  - '긴 정지 화면'(8초 넘게 멈춤): 그 시각에 말과 맞는 화면 변화를 넣고 다시 렌더한다.
  - '소리 급시작/급단절': 그 편집점에 10~30ms 페이드를 넣고, 말끝이 잘렸으면 컷을 0.1~0.3초 늦춘다.
  - 수정 후 check_video.py 를 다시 돌려 문제가 줄었는지 확인한다 (최대 2번 반복).
- AI윙스 인터뷰 편집이면 video-lab\docs\EFFECTS.md 를 읽고 화면 효과를 설치해 내용에 맞는 곳에만 쓴다. update.ps1 로 버전이 바뀌었으면 install_effects.py 를 다시 돌린다(v0.7.1 까지의 개인정보 가림은 글자가 비친다). 설치기가 "직접 고친" 프로그램이라며 멈추면 억지로 덮어쓰지 말고, 개인정보는 이미지에서 먼저 지운다.
- 효과 배치는 video-lab\docs\PLAN_EFFECTS.md 규칙을 따른다: 그래픽 카드는 적게(30초마다 화면의 50% 이하), 카드 사이 사람만 나오는 구간 1.5초 이상, 효과음은 강조 그래픽에만 목소리보다 8~12dB 작게.
- 강조 자막(70편 조사, 많이 쓰이는 방식이며 조회수 효과는 미확인): 한 화면에 한 곳, 강조색은 한 영상에 한 가지, 금액·숫자·기간 먼저, 2~9자. 2분에 3번 안팎, 인터뷰는 1번 정도. 인터뷰에서 노랑은 진행자 질문용으로 비워 둔다.
- 훅: 돈 주제면 실제로 말한 금액을 첫 10초 안, 제목에 쓴 숫자를 첫 30초 안에 나오게 고른다(채널 간 상관, 인과는 미확인). 없는 금액을 만들지 않는다. 컷을 빠르게 하는 것 자체를 목표로 삼지 않는다(366편에서 조회수와 무관).
- 얼굴이 어두운 촬영분만 video-lab\presets\color_face-lift-*.json 을 편집 전 원본에 쓴다(고르는 기준은 video-lab\research\findings\2026-12-16_color.md). 짙은 커튼 세트처럼 이미 밝은 촬영에는 쓰지 않는다.
- 상황별로 쓸 만한 화면 기술은 video-lab\research\findings\2026-12-16_daily_rollup.md 맨 앞 색인에서 찾는다. "구현"만 바로 쓸 수 있고 "연구만"은 아직 코드가 없다.
- 그래픽으로 설명하기보다 실제 증거 화면(수익 화면, 폰 클로즈업, 손 실연)을 우선한다. 촬영 목록: video-lab\research\findings\2026-12-09_proof_footage.md
- 업로드용 파일은 <완성영상>_mastered.mp4 가 있으면 그것을 쓴다 (음량 -14 LUFS, 피크 -1.5 dBTP 이하로 맞춘 사본).
- 검수 결과에서 자주 반복되는 문제는 연구 PC 과제로 넘길 수 있게 _검수.md 를 남겨 둔다.

## 지금 버전으로 되는 것 / 안 되는 것
- 된다: 완성 영상 자동 검수(말끝 잘림 후보, 소리 튐, 긴 무음, 긴 정지 화면, 클리핑, 피크, 검은 화면), 음량·피크 보정 사본.
- 아직: 편집 방식 자체를 바꾸는 개선(질문 카드 길이, 편집점 크로스페이드 자동 적용, 질문 챕터 자막 자동 생성) — 편집 프로젝트 위치를 알면 연결 예정(T0028).
- 한계: 배경음이 깔린 곳의 말끝 잘림은 잘 못 잡는다(T0007 실측). '확인 권장' 항목은 직접 보고 듣고 판단할 것.
