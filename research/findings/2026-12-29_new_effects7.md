> 이 문서는: 2026-12-29 7차 효과(초안) — 기법 DB '분석 완료' 중 71개 효과로 안 되고 인터뷰·강의 롱폼에 쓸 3개 효과(5개 기법: msg = DT-127, notify = DT-45, frame = DT-22·DT-24·DT-21)를 만든 기록. 레퍼런스에서 잰 값·전환 곡선 맞추기와 렌더 재현 오차(프레임별)·props·겹침 규칙·시험·정지 화면·회귀·등록 방법. 작업 폴더 D:/video-lab-work/night1229/fx7 (이하 fx7). lab 등록 전 초안.

## 0. 요약

| 순위 | DB ID | 효과 (type) | 파일 | 시험 (`node tests/…`) | 정지 화면 구간 (fx7/work/stills) |
|---|---|---|---|---|---|
| 1 | DT-127 | 받은 메시지 말풍선 (`msg`) | `effects/wings/Msg.tsx` | `test_msg.mjs` | msg(질문 바, 받은 말 + 내 답), msg_left, msg_body / 멈춤 of_msg_words·of_msg_face·of_msg_cover·of_msg_left3·of_msg_dup |
| 2 | DT-45 | 밤에 맡겨 둔 요청 카드 (`notify`) | `effects/wings/Notify.tsx` + Wings(얼굴 원 아래 그림·자막 검은 글씨) | `test_notify.mjs` | notify(질문 바, 작업 중 → 완료), notify_body(얼굴 원 보임) / 멈춤 of_notify_clash |
| 3 | DT-22 + DT-24 + DT-21 | 장면 틀 씌우기 (`frame`, look `tv`·`photo`·`torn`) | `effects/wings/Frame.tsx` + Wings(photo 자막 검은 글씨) | `test_frame.mjs` | frame_tv(질문 바, 출처 label), frame_photo, frame_torn(카메라 1.25배) / 멈춤 of_frame_cut·of_frame_redact |

- 효과 3개, 기법 5개. 비슷한 셋(TV 틀·흰 액자·찢긴 테두리)은 "지금 컷을 틀 안에 넣는다"는 같은 코드라 `look` 옵션으로 합쳤다(6차 facecam·slide 와 같은 방침).
- 기준 설치: `night1216/motion-camera/orig_v2/editor` 를 `fx7/i71/editor` 로 복사 + score_ed 의 index.ts·Root.tsx·Short.tsx·package.json + node_modules 접합 → `python lab/scripts/install_effects.py fx7/i71` → "설치 완료: 화면 효과 71개". Wings.tsx(LF 로 맞춘) sha256 `69b4a4cc856694c1b72ce93ed57c864eca27f8836ffecad45e6840fc74b53935` = 6차 문서의 71개판 값. 효과 파일은 lab/effects/wings 와 바이트 같음. lab·사용자 프로그램은 안 건드렸다(git 쓰기 없음, 설치기·기법 DB 안 고침).
- 고른 기준: ① DB status '분석 완료' + implementation.code 비어 있음(149개) ② 1~6차 문서에서 이미 빼거나 근사한다고 적은 것 제외 ③ 71개로 안 됨(EFFECTS.md·Wings EVENT 대조) ④ lab-work 에 grid·frame_diff·words 가 있음 ⑤ 일이 작음(Inset 의 MainLayer·clash, Width 의 fitLines·saidNear·rnd, Face 의 faceAt 을 그대로 씀).
  - msg(DT-127): 부업 인터뷰에서 "이런 DM 이 왔어요", "고객이 '…'라고 하더라고요"처럼 받은 메시지를 읽는 장면이 잦다. 지금은 burst(가시 말풍선 — 놀람·반박용)나 자막뿐이라 '누가 보낸 글'이라는 게 안 보인다.
  - notify(DT-45): AI 자동화·에이전트 강의(AI윙스랩·과일장수)의 핵심 문장 "자기 전에 시켜 놓으면 아침에 돼 있다"를 한 장면으로. promptcard(따라 칠 긴 프롬프트)·typed(입력값)와 목적이 다르다 — 시각·상태(작업 중 → 완료)가 핵심.
  - frame(DT-22·24·21): 인터뷰 중 끼워 넣는 지난 영상·재연·강의 장면을 "본편이 아닌 자료"로 구분. 기존 pip(작은 창, 얼굴 유지)·split(나란히)·blurfill(세로 영상)과 달리 지금 컷 자체를 틀에 넣는다. 출처 표시(label)도 붙일 수 있다.
- 대조해서 뺀 것: DT-102(가명 고지 줄 — 레퍼런스 칸을 보니 왼쪽 아래가 아니라 자막 자리 띠. tip `pos:"bottom"`·badge 로 됨), DT-123(오류 + 거대 '???' — bigtype 으로 근사), DT-65(검은 화면 빛나는 글 — punch 로 근사), DT-64(시청 전 주의 카드 — tip `kind:"warn"` 로 근사), DT-90(출처 알약 — tag·badge 로 근사, 출처는 이번 frame `label` 로도 됨), DT-53(썸네일 카드 — 이미지 소재 필요, pip 이미지로 근사), DT-97(입만 흐리게 — 입 추적 필요, Gemini 설명만), DT-98(문답 '/' 자막 — 자막 코어 수정), DT-85(흐린 쇼츠 + 장르명 — blurfill + bigtype), DT-104·89·110·96·145·61·163·79·VJ-20·VJ-22·RC-18·DT-86(소재·도식 그림 필요하거나 움직임이 Gemini 설명만이거나 기존 효과 조합으로 근사), 촬영·전환 계열(6차와 같은 이유). 1~6차에서 뺀 것은 다시 보지 않았다.

## 1. 근거와 측정 (확인한 것 / 추정)

자료: `lab-work/<영상>/grid.jpg`(5초 간격 320x180 칸 → `fx7/big.py` 6배 + 100px 눈금, **±12px**, 잘라 늘린 칸 `fx7/ref/*.jpg`, 이웃 칸 묶음 `ref/neighbors.jpg`), `frame_diff.csv`(160x90 회색 앞 프레임 차·면적·밝기, `fdiff.py`), `words.json`(`words_at.py`), 컷 시트 `sheets/cut_000671.png`(DT-45). 원본 영상은 이 PC 에 없다(D:/video-lab-work/refs 는 info.json 만). 비교 시트(레퍼런스 칸 | 우리 렌더): `fx7/compare_sheet.jpg`(`cmpsheet.py`).

| 효과 | 레퍼런스(화면 확인) | 잰 값 (1920 기준 / frame_diff) | 우리 값 |
|---|---|---|---|
| msg | Sm0k1FeIsgQ 50초 칸: 창가 인물 오른쪽 연회색 반투명 말풍선 + 왼쪽 아래 꼬리, 말풍선 왼쪽 사람 모양 회색 원 | 말풍선 ≈680x130 at x 1100~1780·y 580~710, 글자 ≈52px 한 줄, 원 지름 ≈150 at (975,655). 등장은 48.4~50.1초 흰 번쩍임 전환 속이라 못 잼. 51.47~51.80초 작은 변화(면적 ≤0.044 ≈ 말풍선 넓이) | 칸 x 1100~1860(left 면 대칭), 글 50→34px 두 줄, 말풍선 폭 = 글 폭 + 56(시험 글 636), 프로필 원 지름 130, 받은 말 회색·내 답 노랑(#FEE500), y 없으면 마지막 말풍선 아래 끝 = 자막 줄 40 위 |
| notify | 57IVfvXqUVs 25·30초 칸: 흰 화면 + 파랑·보라 번짐, 가운데 왼쪽 카드(25초 흰 카드 '오후 11:40' + 달 / 30초 검은 카드 + "오늘 찍은 원본으로 편집해 줘" + 파란 막대 '작업 중'), 오른쪽 아래 얼굴 원 | 카드 ≈640x490 at x 460~1100·y 285~775. 22.37초 컷(면적 0.984) 다음 흰 카드가 옅게 → 진하게(컷 시트 6장), 25.37초 한 프레임 검은 카드(면적 0.171), 30.30초 한 프레임 끝(0.159) | 카드 680x440 가운데 (960,450)(아래 끝 670 = 어느 자막 줄보다 위), 시각 32px, 요청 40→28px 두 줄, 막대 90px 안 빛이 1.2초마다 |
| frame tv | DZ1BDHw0_sU 30초 칸: 어두운 TV 몸체, 둥근 화면 ≈ x 140~1460·y 95~965, 오른쪽 조절판, 화면 속 색이 바램 | 26.53~26.90초 깜빡임(밝기 10↔70 세 번), 26.95~27.65초 밝아짐, 끝 33.08~33.20초 | 화면 1360x765 at (100,80) 둥근 70, sepia .35·saturate .6·주사선·안쪽 어둡게, 오른쪽 조절판 330x760 |
| frame photo | TcFgMnoT96Q 95초 칸: 흰 바탕 가운데 ≈650x505 작은 영상 액자, 아래 회색 번짐 | 시작 90.30초(면적 0.829)·끝 98.80초(0.975) 한 프레임, 93.27초 액자 속 컷(0.254) | 768x432 at (576,230), 흰 테두리 10 + 그림자, 바탕 #FBFAF6 + 아래 회색 |
| frame torn | LyisEZn49SU 60·65초 칸: 파란 바탕 + 흰 찢긴 종이 가장자리, 영상 ≈ x 40~1880·y 40~1050 | 시작 58.23초(0.918)·끝 67.40초(0.878) 한 프레임, 65.10초 속 컷(0.629)에도 틀 유지 | 1808x1017 at (56,40), 종이 둘레 22px·26px 간격 ±9px 흔들림(고정 난수), 바탕 #3341D6 |

- 확인한 것: 위 자리·크기(칸 측정 ±12px), frame_diff 시각·면적·밝기, words 시각, DT-45 컷 시트.
- 추정·못 본 것: DT-127 말풍선이 나온 순간(흰 번쩍임 전환에 묻힘)과 51.47초 변화가 정말 두 번째 말풍선인지(원본 없음). DT-45 30.30초 뒤 0.2초 작은 변화(cubic-out 0.27초, RMSE 0.003)가 무엇인지(완료 표시? 다음 카드?) — 만들지 않았다. DT-22 TV 화면 속 색 바램 정도는 눈대중. DB 의 DT-22 설명("과거 방식 예시")과 달리 TV 동안 말은 "이제 노트북 한대만으로 … 만들어낼 수 있는 시대죠"(26.94~32.26) — 틀의 뜻이 '과거'인지 말로는 확인 못 함. 조회수와의 관계는 보지 않았다(상관일 뿐).

### 1.1 전환 곡선 — 레퍼런스 → 모델 → 렌더 (프레임별, `fit7.py` → `fit7_out.json`·`curves/ref_*.csv`, `compare7.py` → `compare7_out.json`·`curves/*_cmp.csv`)

진행률 = (앞 프레임 차 − 창 안 중앙값) 누적 / 전체(fx6 fit6.prog 그대로), TV 켜짐만 밝기 (L−L0)/(L1−L0). 후보: linear·cubic-out·cubic-io·sine-io·bezier(.16,1,.3,1)·bezier(.2,.6,.2,1)·expo-out·spring(질량 1, 감쇠 6~30·강성 80~400)·step(한 프레임). 렌더는 같은 잣대로 CPU(swangle) 연속 프레임을 잰다.

| 전환 | 레퍼런스 맞추기 (RMSE, 프레임 수) | 코드 모델 | 렌더 vs 레퍼런스 (프레임별 RMSE · 최대, 점 수) |
|---|---|---|---|
| torn 시작 (DT-21 58.23초) | **step 0.026**, cubic-io 0.086 (12) | 컷 한 프레임 | **0.044 · 0.062** (7) |
| torn 끝 (DT-21 67.40초) | **step 0.010**, cubic-io 0.118 (12) | 컷 한 프레임 | **0.006 · 0.011** (7) |
| photo 시작 (DT-24 90.30초) | **step 0.062**, cubic-io 0.091 (13) | 컷 한 프레임 | 같은 렌더(torn 시작)와 **0.049 · 0.076** (7) |
| photo 끝 (DT-24 98.80초) | **step 0.003** (13) | 컷 한 프레임 | 렌더 안 잼(끝과 같은 코드 경로) |
| TV 켜짐 (DT-22 26.95~27.65초) | **어떤 모델로도 안 맞음**: spring(6·80) 0.266, linear 0.368 (21) — 앞의 깜빡임이 밝기를 흔듦 | 컷 한 프레임(깜빡임·밝아짐 안 함) | 안 잼. 원자료 `curves/ref_frame_tv_on.csv` |
| TV 끝 (DT-22 33.08초) | cubic-io 0.065(0.18초), step 아래 4위 밖 (13) | 컷 한 프레임 | 안 잼(3프레임 디졸브로 보이나 끝 컷 하나라 따르지 않음) |
| notify 흰 카드 (DT-45 22.40초~) | **expo-out 0.025(0.40초)**, bezier(.16,1,.3,1) 0.026, cubic-out 0.034(0.21초) (13) | 바탕은 컷, 카드는 expo-out 0.40초 | **0.041 · 0.073** (12, 컷 다음 프레임부터) |
| notify 검은 카드 (DT-45 25.37초) | **step 0.054**, cubic-io 0.076 (12) | 한 프레임 | **0.066 · 0.107** (7) |
| notify 끝 (DT-45 30.30초) | step 0.099, cubic-io 0.116 (13) — 둘 다 크다 | 한 프레임(컷) | 안 잼 |
| msg 말풍선 (DT-127 51.47초, 짝 추정) | **spring(30·340) 0.008**, sine-io 0.018 (16) | remotion spring(감쇠 30·강성 340·질량 1), 투명도 + 0.85→1 크기 | **0.057 · 0.124** (15, 멈춘 화면 위에서 잼) — 렌더가 레퍼런스보다 반 프레임쯤 늦게 오름 |

- 결론: 틀(frame)·카드 전환은 레퍼런스대로 컷/한 프레임(5구간 중 4구간 step 최선, 다음 모델보다 RMSE 1.5~40배 작음). 곡선이 맞은 곳은 notify 카드 나타남(expo-out 0.4초)과 msg 말풍선(spring 30·340)뿐이라 그 둘만 곡선을 넣었다.
- TV 켜짐 깜빡임은 일부러 안 했다: 1프레임마다 밝기가 크게 뒤집혀(면적 0.64~0.73) 번쩍임 검사(check_flash)에 걸릴 꼴이고 모델로도 안 맞았다.
- 렌더 1차에서 msg 를 인물 영상 위에서 쟀더니 인물 움직임이 누적돼 RMSE 0.290 → 멈춘 녹화(screen.mp4) 위에서 다시 재 0.057. 코드는 안 바꿨다(잣대 문제).
- 주기적 줌·움직임 없음. frame 의 카메라 확대는 이미 있는 카메라 키를 틀 안에서 그대로 따른 것.

### 1.2 언제 (말과의 시간차, 레퍼런스 받아쓰기)
- notify(DT-45): 흰 카드 화면 22.37초 = "영상"(22.22) +0.15초 컷(문장 "영상 편집을 누군가에게 맡기지 않아도 될 정도로" 시작), 검은 요청 카드 25.37초 = "자기"(25.46) **−0.09초**("자기 전에 클로드한테 딱 이렇게 시켜놓고"), 끝 30.30초 = 다음 문장 "클로드한테"(30.10) +0.20초. 권장: t0 = 그 꼭지 첫 문장 컷, tt = "자기 전에/시켜 놓고"류 첫 단어 −0.1초, t1 = 다음 문장 첫 단어 뒤 컷.
- frame torn(DT-21): 58.23초 = "이"(58.08) +0.15초("이 친구가 초자립 AI 강의를 듣고 있더라고요"), 끝 67.40초 = "오프라인"(67.58) −0.18초. 권장: 끼운 장면을 말하는 문장 첫 단어 직후 컷 ~ 다음 꼭지 첫 단어 직전 컷.
- frame photo(DT-24): 90.30초 = "구했죠"(89.38) +0.92초(문장 사이 쉼), 끝 98.80초 = "다시"(98.84) −0.04초. 권장: 문장 사이 쉼의 컷에서 들어가 다음 꼭지 첫 단어에 나온다.
- frame tv(DT-22): 깜빡임 26.53초 = "파괴되었습니다"(26.44) +0.09초, 화면 켜짐 ≈"이제"(26.94), 끝 33.13~33.20초 = "단순히"(33.20) −0.07초.
- msg(DT-127): 못 잼(레퍼런스는 내레이션 없는 재연 장면, 50초 앞뒤 받아쓰기 단어 2개). 권장(가설): item.t = 그 메시지를 읽기 시작한 단어(우리 검사는 ±3초 안 말한 말만 허용).

## 2. 효과별 쓰는 곳·props·겹침 규칙

공통: 시각은 섹션 타임라인 초. 넘치거나 검사에 걸리면 렌더를 멈추고 무엇을 고칠지 알린다. 겹침 검사는 Inset.tsx `clash`(같은 시간 0.05초 넘게). 자막 줄은 rank·lens 와 같은 값(hook 345·intro/outro 250·body 210, 질문 바 +54).

### 2.1 msg — 받은 메시지 말풍선 (Msg.tsx)
- 쓰는 곳: 인터뷰·사례에서 받은 문자·DM·카톡을 그대로 읽을 때 2~8초. 말풍선 글은 **말한 말 그대로**(±3초, Width `saidNear`). 실명·연락처가 든 메시지는 쓰지 않는다.
- props: `{"type":"msg","t0":50.0,"t1":54.0,"name":"모르는 번호","face":{"x":930,"y":330,"r":150},"items":[{"text":"고수익 미션 참여해 보실래요?","t":50.2},{"text":"무슨 미션이요?","t":51.4,"me":true}]}` (선택 `side`:"left", `y` = 첫 말풍선 위 끝)
- 검사: 1.5~15초, items 1~4·시간 순·t 범위, 말 안 한 글, 34px 로도 두 줄 넘침, 자막 줄까지·화면 위(120)로 넘침, body 얼굴 원(facecam 반영), `face` 를 주면 말풍선·프로필 원이 얼굴을 덮음(t0·t1 카메라), **같은 글이 그 동안 말 자막에도 나옴**(그 자막을 지우라고 멈춤 — burst 와 같은 이유), name 8자, 같은 시간 옆 패널·화면 덮는 효과·burst·다른 msg(`MSG_BUSY`).
- 주의: 인물이 가운데 크게 있는 컷은 어느 칸이든 몸·얼굴에 걸리기 쉽다(정지 화면 msg 는 어깨 위). `face` 를 꼭 넣어 확인한다. hook(큰 자막)에서 3개면 얼굴 높이까지 올라와 멈춘다(of_msg_left3).

### 2.2 notify — 밤에 맡겨 둔 요청 카드 (Notify.tsx + Wings)
- 쓰는 곳: 자동화·에이전트 강의에서 "자기 전에 시켜 놓으면 아침에 돼 있어요" 3~6초. 요청 문장은 **편집 글**(장면 예시 — 레퍼런스도 말하지 않은 문장). 시청자가 따라 칠 프롬프트면 promptcard·typed. `done` 은 다음 컷에 실제 결과물이 이어질 때만.
- props: `{"type":"notify","t0":22.4,"t1":30.3,"time":"오후 11:40","text":"오늘 찍은 원본으로 편집해 줘","tt":25.4}` (선택 `status`, `done`:{"t":29,"text":"완료"})
- 그리기: 화면 전체 밝은 바탕(컷) + 카드. Wings 가 notify 를 **얼굴 원보다 먼저** 그린다(body 에서 얼굴 원이 보임, notify_body). 밝은 화면 동안 말 자막 검은 글씨(Subs onPaper).
- 검사: 2~12초, time·status·done.text 8자, text 28px 두 줄, tt(t0~t1-1)·done.t(tt+0.5~t1-0.5) 범위, 질문 바·고지·가림·xfade·facecam(left) 말고 같은 시간 효과 전부, facecam big(어둡게 층이 카드 위).

### 2.3 frame — 장면 틀 씌우기 (Frame.tsx + Wings)
- 쓰는 곳: 인터뷰에서 끼워 넣은 장면 동안 2~10초 — `tv` 예전 방식·옛 영상, `photo` 출연자의 지난 영상·옛 모습, `torn` 따로 찍은 재연·강의 장면. 지금 말하는 본 장면에는 쓰지 않는다(틀이 '다른 때'로 읽힌다). 출처가 남의 영상이면 `label`("출처 : …").
- props: `{"type":"frame","t0":58.2,"t1":67.4,"look":"torn"}` / `{"type":"frame","t0":26.5,"t1":33.1,"look":"tv","label":"출처 : 픽사"}` (선택 `color` = torn 바탕)
- 그리기: 틀 안 = 카메라가 적용된 인물 화면 전체(Inset MainLayer, slide 창과 같은 방식)를 틀 크기로. photo 동안 자막 검은 글씨.
- 검사: body, look, label 20자, 1~20초, **t0·t1 이 컷이 아님**(facecam 과 같은 컷 목록 `faceCuts`, 1프레임 오차), 같은 시간 화면 전체 효과·원본 좌표 효과(callout·ring·krw·lens·click·pick·marker·box·scan·capture·keys 등 — 틀 안으로 안 따라감)·burst·factcheck, **가림(redact)** — t0·t1 없는 가림(구간 전체)도 따로 잡는다(틀 안은 가림 없이 다시 그림).

## 3. 시험 결과 (fx7/lab 에서 돌린 출력, `fx7/tests_out.txt`)

| 명령 | 출력 | 무엇을 보나 |
|---|---|---|
| `node tests/test_msg.mjs` | `test_msg ok 50 636 1015` | 글 50px·첫 말풍선 폭 636·프로필 원 가운데 x 1015. 받은 말 = 칸 안쪽(x 1100), 내 답 = 바깥 끝(1860), 왼쪽 대칭(820·60), y 없으면 마지막 아래 끝 790, 한 프레임씩 늘고 t1 에 끝. 길이·개수·말 안 한 글·순서·t 범위·두 줄 넘침·side·name·자막 줄(830·735·질문 바 776)·화면 위·burst·slide·같은 말 자막·body 얼굴 원·face(카메라 1.6배 포함) → 멈춤, facecam left·질문 바·고지·pick·다른 말 자막 통과 |
| `node tests/test_notify.mjs` | `test_notify ok 40 680 0.4` | 요청 글 40px·카드 폭 680·나타남 0.4초. 단계(없음 → 흰 → 검은 → 완료) 한 프레임씩, tt 없으면 처음부터 검은 카드, expo-out 값, 카드 아래 끝 < 681, 두 줄 맞춤. 길이·time·8자·text·두 줄 넘침·tt·done.t·done.text·callout·facecam big → 멈춤, 질문 바·고지·facecam left 통과 |
| `node tests/test_frame.mjs` | `test_frame ok 1360 768 1808 226` | 틀 안 폭 tv 1360·photo 768·torn 1808(셋 다 16:9·화면 안), photo 아래 < 830, 찢긴 가장자리 점 226개·같은 모양. body·look·label 20자·길이·컷 아님·redact(시각 있음/없음)·callout·split → 멈춤, 1프레임 오차 컷·질문 바·고지·badge·xfade 통과 |

- 시험 편집기 `tsc --noEmit --strict --jsx react-jsx --moduleResolution bundler --module esnext --target es2022 --skipLibCheck src/index.ts` **exit 0** (마지막 수정 뒤).
- 시험은 fx5·fx6 과 같은 방식(순수 함수 블록만 잘라 Width·Inset(·Face) 블록과 합쳐 node 로 실행). 새 파일은 Wings 를 모듈 맨 위에서 값으로 쓰지 않는다(타입·렌더 때 부르는 camAt 만).

## 4. 렌더 확인 (RENDER.lock, CUDA_VISIBLE_DEVICES=-1, Chrome gl=swangle = CPU)

- `fx7/run_stills.sh`(잠금 → 연속 프레임 `seq_cpu.mjs` → 정지 화면 `stills_cpu.mjs` 0.5·1.5·2.5·3.5·4.5·5.5초 = 프레임 15·45·75·105·135·165). 로그 render1~5(22:39~), 회귀 `run_reg.sh`·`run_reg2.sh`(render_reg·render_reg2). 잠금은 매번 스크립트가 풀었다(한 번에 20분 안).
- 연속 프레임: msg_seq 27~45, notify_seq 27~45·85~95, frame_seq 55~65·115~125.
- 일부러 틀린 구간은 모두 뜻한 말로 멈춤: of_msg_words("강의 결제하세요 … 말한 말이 아닙니다"), of_msg_face("말풍선(1505,…)이 얼굴 원에 걸립니다"), of_msg_cover("…얼굴(1000,520 반지름 220)을 덮습니다"), of_msg_left3(hook 세 개 → 얼굴), of_msg_dup("말 자막 … 같은 말입니다"), of_notify_clash("callout(1~3)"), of_frame_cut("2.5초는 컷이 아닙니다"), of_frame_redact("같은 시간에 가림(redact)").
- 렌더를 보고 고친 것: ① msg 말풍선이 가운데 인물 얼굴을 덮음(y 300 고정) → 기본을 '마지막 말풍선 아래 끝 = 자막 줄 40 위'(레퍼런스처럼 가슴 높이)로 바꾸고 `face` 검사 추가. ② 이름표가 흰 화면(body)에서 안 보임 → 어두운 알약. ③ 말풍선과 같은 말이 아래 자막에 두 번 나옴 → 같은 말 자막이면 멈춤. ④ torn 종이 띠가 너무 가늘었음(≈7px) → 둘레 22px·흔들림 18. ⑤ of_frame_redact 가 멈추지 않음 — 가림은 t0·t1 을 빼면 구간 전체인데 clash 가 시각 없는 항목을 못 봄 → Frame 에서 따로 검사. ⑥ DB 의 출처 표시(DT-22 "출처 : 픽사")를 보고 `label` 추가.
- 눈으로 본 것(시트 `fx7/work/sheet_<구간>.jpg`, 확대 `work/zoom1.jpg`(torn 모서리·말풍선)·`work/zoom_tv_label.jpg`, 비교 `fx7/compare_sheet.jpg`):
  - msg: 1.0초 첫 말풍선 + 프로필 원 + 이름표, 2.0초 노란 내 답, 질문 바 위, 말풍선과 다른 말 자막만 나옴. msg_left: 좌우 대칭, 두 번째 받은 말은 프로필 원 없이 같은 쪽 정렬, 3.5초 프레임에 spring 중간(반투명). msg_body: 화면 녹화 위 오른쪽 위, 얼굴 원과 안 겹침(녹화 글은 가린다 — 쓰는 사람 판단).
  - notify: 0.5초 바탕만(카드 0) → 1.5초 흰 카드 → 2.5·3.5초 검은 카드 + 작업 중 막대(막대 빛 자리가 프레임마다 다름) → 4.5·5.5초 초록 ✓ 완료, 자막 검은 글씨, 질문 바 그대로. notify_body: 얼굴 원이 카드 화면 위에 보임(레퍼런스와 같음).
  - frame: tv 2.5·3.5초 TV 틀(바랜 색·주사선·조절판), 0.5·1.5·4.5·5.5초 원래 화면, 출처 알약이 둥근 모서리 안. photo 흰 바탕 작은 액자 + 검은 자막. torn 파란 바탕 + 찢긴 흰 종이 + 틀 안에서 카메라 1.25배 확대가 그대로.
- 회귀: 6차 시험 props 8구간(slide·slide_navy·face_left·face_big·pick·reg_factcheck_body·reg_income·reg_tier_hook_qbar) × 3장을 71개판 Wings 와 fx7 Wings 로 찍어 화소 비교(`regdiff.py`) → 24장 중 19장 같음, 5장이 자막 글자 자리에서 최대 1~5단계 차. **71개판을 다시 찍어 71개판끼리 비교해도 같은 장(slide_navy 0075 4,572화소 최대 1, reg_tier_hook_qbar 0075 17,751화소 최대 5)이 같은 크기로 다름** → swangle 잡음 범위, 회귀 없음으로 판단(같은 판 재렌더로 확인한 것은 2구간뿐).

## 5. 등록 방법 (메인 세션이 install_effects / wings-effects.patch 에 넣을 것 — 나는 안 고침)

- 새 파일 3개를 `effects/wings/` 와 설치 대상 `editor/src/wings/` 에: `Msg.tsx Notify.tsx Frame.tsx` (staged 사본 = fx7/i71/editor/src/wings 와 바이트 같음, 줄바꿈 LF). Msg 는 Face 의 `faceAt`·Inset 의 `clash`·Width 의 `fitLines·saidNear·textW`, Notify 는 `clash`·`fitLines`, Frame 은 `clash·MainLayer`·Width 의 `rnd` 를 쓴다.
- 시험 3개 `tests/test_{msg,notify,frame}.mjs` → `lab/tests/`.
- Wings.tsx 변경 `fx7/wings_fx7.diff`(71개판 sha256 `69b4a4cc…` 대비 5곳, +/− 13줄, 본문 CRLF — `patch --binary -p1` 로 적용해 결과가 같은 것 확인): ① import 3줄 ② Subs onPaper 에 notify·frame photo ③ derive: `msg·notify → {...e, _style, _bars, _words, _subs, _evs: [...p.events, ...add]}`, `frame → {...e, _style, _evs, _clips, _cuts: faceCuts(p)}` ④ EVENT 에 3개 ⑤ ORDER 에 `'frame'`(redact 뒤), `'notify'`(slide 뒤), `'msg'`(burst 앞) + notify 를 얼굴 원보다 먼저 그리는 줄(그리고 뒤 목록에서 뺌). 결과 Wings.tsx sha256(LF) `f64c4f359d5d59f63ca09946831bbd261121323b083d06f0def2108a6782a388`(사본 `fx7/Wings.74.tsx`).
- install_effects.py: NEW 에 3개 파일, DONE 에 "msg: Msg"·"notify: Notify"·"frame: Frame", 메시지 71 → 74개·새 파일 32 → 35개, OLD 에 71개판 Wings 해시(`69b4a4cc856694c1b72ce93ed57c864eca27f8836ffecad45e6840fc74b53935`) 추가.
- plan_effects.py: 셋 다 자동 배치 대상 아님(msg 는 읽은 메시지 고르기, notify 는 장면 판단, frame 은 끼운 장면·컷 판단 — 편집 Claude 가). notify·frame 은 화면 전체 배타(CENTER 취급)로 두면 좋다.
- EFFECTS.md 표에 2절 세 줄(효과 수 71 → 74, 새 파일 목록, 시험 안내). 다른 효과 쪽 clash 목록에는 새 type 을 넣지 않았다(새 효과 쪽이 멈춘다 — 4~6차와 같은 방침).
- 기법 DB: DT-127 → `effects/wings/Msg.tsx (msg)`, DT-45 → `effects/wings/Notify.tsx (notify)`, DT-22·DT-24·DT-21 → `effects/wings/Frame.tsx (frame, look tv·photo·torn)`, doc = research/findings/2026-12-29_new_effects7.md.

## 6. 한계 · 확인 못 한 것 · 다른 파일에서 본 문제

- 레퍼런스는 기법마다 1편, grid 칸(±12px)·frame_diff(160x90)·컷 시트 1장(DT-45)뿐. DT-127 등장 시각은 못 쟀고 51.47초 짝도 추정. TV 켜짐은 어떤 모델로도 안 맞았다(원자료 `curves/ref_frame_tv_on.csv`).
- msg 의 얼굴 피하기는 `face` 를 줄 때만 검사한다(얼굴 위치를 모르면 못 막는다). 말풍선이 몸·손·화면 속 글을 가리는지는 검사하지 않는다.
- notify 요청 문장은 편집 글이라 말한 말 검사를 안 한다 — 지어낸 '완료'·결과를 띄우지 않도록 `done` 은 결과 화면이 이어질 때만 쓴다(규칙, 검사 없음).
- frame 틀 안은 MainLayer 다시 그리기라 xfade 확대·디졸브를 따라 하지 않는다(slide 창과 같은 shortcut). B롤 구간 위에서는 B롤이 위에 그려져 틀이 안 보인다(시험 안 함). split·blurfill 과는 같은 시간 금지.
- 실제 출연자·강의 소재로는 안 했다(합성 시험 소재, words 는 시험용). 소리는 듣지 않았다. GPU(기본 gl) 렌더, outro, xfade·B롤과의 조합, 전체 영상 렌더(움직임 이어 보기)는 하지 않았다. 시청 효과는 검증 전이다.
- **다른 파일 문제(고치지 않음, 보고만)**: ① Inset.tsx `clash` 는 t0·t1 이 없는 항목을 못 잡는다 — 가림(redact)은 t0·t1 을 빼면 구간 전체(Wings derive)라, `redact` 를 막는 목록을 가진 효과들도 시각 없는 가림과 같이 쓰면 안 멈춘다. ② Slide.tsx 는 OK 목록에 `redact` 가 있어 가림과 같은 시간에 쓸 수 있는데, 오른쪽 아래 창은 MainLayer 로 가림 없이 다시 그리므로 가린 곳이 창 안에 보일 수 있다(렌더로는 확인 안 함 — 추정).
