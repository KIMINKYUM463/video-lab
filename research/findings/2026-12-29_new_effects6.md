> 이 문서는: 2026-12-29 6차 효과(초안) — 기법 DB '분석 완료' 중 68개 효과로 안 되고 정보형 롱폼·강의·부업에 쓸 3개 효과(5개 기법: facecam = DT-76·DT-121, slide = RC-11·DT-56, pick = DT-108)를 만든 기록. 레퍼런스에서 잰 값·전환 곡선 맞추기와 렌더 재현 오차·props·겹침 규칙·시험·정지 화면·회귀·등록 방법 (fx6). lab 등록 전 초안이며 옮길 이름은 research/findings/2026-12-29_new_effects6.md.

## 0. 요약

| 순위 | DB ID | 효과 (type) | 파일 | 시험 (`node tests/…`) | 정지 화면 구간 (fx6/work/stills) |
|---|---|---|---|---|---|
| 1 | DT-76 + DT-121 | 얼굴 원 자리 바꾸기 (`facecam`, mode `left`·`big`) | `effects/wings/Face.tsx` + Wings FaceLayer·QBar | `test_face.mjs` | face_left(질문 바), face_big(질문 바), face_lens, face_fact, face_seq / 멈춤 of_face_cut·of_face_lens |
| 2 | RC-11 + DT-56 | 주제 슬라이드 + 말하는 사람 창 / 남색 '적용' 정리 카드 (`slide`, theme `light`·`navy`) | `effects/wings/Slide.tsx` + Wings Subs | `test_slide.mjs` | slide(질문 바), slide_navy, slide_hook_qbar, slide_seq / 멈춤 of_slide_words·of_slide_clash |
| 3 | DT-108 | 후보 번호 배지 (`pick`) | `effects/wings/Pick.tsx` | `test_pick.mjs` | pick(얼굴 원), pick_cam, pick_left(facecam), pick_click(click), pick_seq / 멈춤 of_pick_face·of_pick_close |

- 효과는 3개(type 3개), 기법은 5개다. 비슷한 둘을 각각 type 으로 만들면 같은 코드가 두 벌이 되어 옵션으로 합쳤다(facecam 의 mode, slide 의 theme·face). 브리프의 "4~5개"를 type 수로 세면 모자란다 — 기법 수로 5개.
- 기준 설치: `orig_v2/editor` 를 `fx6/i68/editor` 로 복사 + score_ed 의 index.ts·Root.tsx·Short.tsx·package.json(fx5 i63 과 md5 같음) + node_modules 접합(night1216/motion-camera) → `python lab/scripts/install_effects.py fx6/i68` → "설치 완료: 화면 효과 68개". Wings.tsx 줄바꿈 LF 로 맞춘 sha256 `cea29264…` = fxreg5/ed68 와 같음. 효과 파일은 lab/effects/wings 와 바이트 같음. 사용자 프로그램·lab 은 안 건드렸다(git 쓰기 없음).
- 고른 기준: ① DB status '분석 완료' + implementation.code 비어 있음(161개 중) ② 정보형 롱폼·강의·부업 실습에 바로 붙음 ③ 68개로 안 됨(EFFECTS.md·Wings EVENT 대조) ④ lab-work 에 grid·frame_diff·words 가 있어 잴 수 있음 ⑤ 일이 작음(Inset 의 MainLayer·clash, Width 의 saidNear·fitLines, 기존 FaceLayer 를 그대로 씀).
  - facecam: AI윙스 강의(body)는 화면 녹화 + 오른쪽 아래 얼굴 원이 늘 같은 자리라, 녹화 속 오른쪽 아래 버튼·글을 가리고(레퍼런스 DT-76 이 피하는 바로 그 문제) 설명 구간에도 얼굴이 작다(DT-121). body 구간 전부에 걸리는 개선이라 1순위.
  - slide: 강의·인터뷰에서 주제를 바꾸며 근거 줄을 쌓되 말하는 사람은 계속 보이게(canvas 는 사람을 가림, checklist 는 옆 패널). 같은 틀로 '그럼 우리는?' 적용 카드(DT-56)도 된다.
  - pick: 썸네일 시안·상품·숙소처럼 후보를 띄우고 "몇 번?"을 묻는 부업 강의 장면. body 얼굴 원과 같이 나오는 레퍼런스라 얼굴 원 조합 검사를 같이 만들었다.
- 대조해서 뺀 것: DT-11(전후 카드 + 금색 테두리 — 기존 `compare` VS 카드 + winner 강조와 같음), DT-57(하루 일과 카드 — `timecall`(새벽 → 출근 전)·`checklist` 로 됨), DT-43(판서 번호 노란 띠 — 자막 `box:'yellow'` 로 됨), DT-63(첨삭 빨간 상자 + 측정 라벨 — `callout` 으로 됨), DT-33(비유 자막 위 정식 용어 — `dict` 로 근사), DT-34('해설' 머리표 — 자막 코어를 고쳐야 하고 aside 로 근사, 다음 후보), DT-74(자료 하단 띠 — 근거가 한 칸뿐, DB 도 "확신 낮음"), DT-47(플레이어 목업 + 수정 요청 태그 — 외주 편집 한 종류에만, stack·checklist 로 근사), DT-92(공통점 + 인물 카드 — 여러 출연자 모음 편집이라 AI윙스에 드묾), DT-118(교재 표지 카드 — 슬라이드 인은 Gemini 설명만, pip 이미지로 근사), DT-138(QR 띠 — QR 이미지 필요, badge 로 근사), DT-162(인물 뒤 글자 — 인물 분리(누끼) 필요), DT-18(남의 조회수 다발 → 내 숫자 — 대비 장면이 Gemini 설명만), DT-111·115·116·125·129(손그림 도식 — 그림 소재·움직임 Gemini 설명만), RC-01~10·14·15·17(근거 영상이 lab-work 에 없거나(채널명만) 기존 namecard·chapter·subscribe·badge 와 겹침), RC-13(머리 주위 아이콘 — 로고 사용권 필요), RC-19·21(teaser·countlist 로 근사), 촬영 계열(DT-13·25~28·35~39·48~52·67·75·93·94·109·113·120·139·149·157~159, RC-16·20·22~24)·전환 계열(DT-68~71·137·140, DT-17).

## 1. 근거와 측정 (확인한 것 / 추정)

자료: `lab-work/<영상>/grid.jpg`(5초 간격 320x180 칸, `fx5/big.py` 6배 + 100px 눈금 **±12px**), `sheets/cut_*.png`(컷 전후 6프레임), `frame_diff.csv`(160x90 회색 앞 프레임 차·20 넘게 바뀐 비율·평균 밝기, `fx5/fdiff.py`), `words.json`(`fx5/words_at.py`). 원본 영상은 이 PC 에 없다(refs/ 는 info.json 만). 비교 시트(레퍼런스 칸 두 장 | 우리 렌더): `fx6/compare_sheet.jpg`(`cmpsheet.py`).

| 효과 | 레퍼런스(화면 확인) | 잰 값 (1920 기준 / frame_diff) | 우리 값 |
|---|---|---|---|
| facecam left | _viuw1xaVN0 25·30초 칸 얼굴 원 오른쪽 아래, 35초 칸 왼쪽 아래(화면 녹화 위), 37.97초 컷 시트에도 왼쪽 | 지름 ≈420. 24.19초 컷 시트: 원이 컷 첫 프레임부터 제자리(자라거나 미끄러지지 않음). 30~35초 사이 유일한 큰 컷 33.37초(면적 0.886) | 기존 얼굴 원(356, 가운데 1738,890)을 좌우 대칭(182,890)으로, 컷에서 한 프레임 |
| facecam big | Rq4ot7EOL08 45~65초 칸: 어두운 앱 화면 위 가운데 큰 인물(누끼), 70초부터 오른쪽 아래 작은 인물 | 바뀜 65.38초 **한 프레임**(60fps 파일, 면적 0.266, 앞뒤 프레임 0.03 아래) | 화면 녹화 50% 어둡게 + 얼굴 원 지름 620 at (960,470) — 누끼가 아니라 원 |
| slide light | _a_s53i1q9k 5·10·15초 칸: 흰 슬라이드, 왼쪽 위 '인터뷰' 작은 알약 + 굵은 질문 제목 + ■ 글머리 줄 1→2개, 오른쪽 아래 ≈570x330 창에 말하는 사람 화면 전체 | 줄 등장 후보 5.91초(면적 0.069)·7.34초(0.041) 한 프레임씩. 12.30초(0.108) 제목 바뀜 | 제목 64px(→44), 줄 46px(→34, 두 줄까지), 창 560x315 오른쪽 60·아래 = 자막 줄 |
| slide navy | ibKYbTFYx8Y 85~90초 칸: 남색 모눈 화면, 하늘색 '한국 적용' 제목, 흰 줄 2개 | 등장 85.43초 컷(면적 0.741), 첫 줄 86.90초 한 프레임(0.030), 퇴장 93.83초 컷(0.719) | #12224a + 48px 모눈, 제목 #7CC4FF, 창 없음(face:false) |
| pick | VIPG9sRSpBA 115초 칸: 숙소 사진 6장 위 빨간 고리 + 빨간 숫자 ①~⑥(바탕 없음), 각 사진 왼쪽 아래, 오른쪽 아래 진행자 얼굴 원 | 배지 지름 ≈104(±12, `ref/pick_big23.jpg`). 배지 화면 113.58초 한 프레임(면적 0.548, 컷). 1번~6번을 세는 113.46~115.44초 동안 0.3 문턱 넘는 변화 없음 = 처음부터 다 붙어 있음 | 지름 104, 고리 7px 빨강 + 숫자 64px 빨강, 흰 테두리·번짐을 얇게(아무 화면에서나 읽히게 — 레퍼런스에 없음). 기본 t0 에 다 같이, 선택 t 로 번호마다 |

- 확인한 것: 위 자리·크기(칸 측정 ±12px), frame_diff 시각·면적, words 시각, 24.19초 컷 시트의 원.
- 추정·못 본 것: DT-76 의 자리 바뀜이 33.37초 컷인지(30초·35초 칸 사이 유일한 큰 컷이라는 것만, 그 컷 시트는 없음). RC-11 의 5.91·7.34초가 줄 등장인지 자막 바뀜인지(둘 다 한 프레임이라 못 가림). DT-121 의 큰 인물은 누끼(배경 제거)인데 우리는 원으로 했다(누끼는 촬영·분리 작업이 필요). 조회수와의 관계는 보지 않았다(상관일 뿐).

### 1.1 전환 곡선 — 레퍼런스 → 모델 → 렌더 (프레임별, `fit6.py` → `fit6_out.json`·`curve_ref_*.csv`, `compare6.py` → `compare6_out.json`·`curve_*_cmp.csv`)

진행률 = (앞 프레임 차 − 창 안 중앙값(말·자막 잡음)) 누적 / 전체, 전환 ±0.2초 창. 후보: fx4 fit.py 의 linear·cubic-out·bezier(.16,1,.3,1)·bezier(.2,.6,.2,1)·expo-out·spring(감쇠 6~30·강성 80~400) + cubic-io·sine-io(시작 s·길이 D 0.05~0.64초 격자) + **step**(한 프레임에 0→1, 시작 s 만). 렌더는 같은 잣대로 CPU swangle 연속 프레임을 잰다. 렌더·레퍼런스를 각자 맞춘 전환 시각 기준 −3~+3 프레임(7점)에서 비교.

| 전환 | 레퍼런스 맞추기 (RMSE, 프레임 수) | 코드 모델 | 렌더 vs 레퍼런스 (7프레임 RMSE · 최대) |
|---|---|---|---|
| 큰 인물 → 작은 자리 (DT-121, 65.38초) | **step 0.030**, 다음 cubic-io 0.115(D 0.18), sine-io 0.146, spring 0.163 (23점, 60fps) | 한 프레임 (facecam big→left, 60f) | **0.064 · 0.153** (렌더는 얼굴 영상 움직임이 앞 3프레임에 섞임, 전환 프레임 면적 0.989 = 어둡게 한 것이 풀림) |
| 얼굴 원 모서리 이동 (DT-76, 33.37초 추정) | **step 0.045**, cubic-io 0.068(D 0.13) (12점) | 한 프레임 (left→원래 자리, 135f) | **0.050 · 0.078** |
| 번호 배지 등장 (DT-108) | **step 0.002**, cubic-io 0.123 (12점) | 한 프레임 (t0, 15f) | **0.019 · 0.042** |
| '적용' 카드 등장 (DT-56) | **step 0.002**, cubic-io 0.123 (12점) | 컷 (slide t0, 9f) | **0.007 · 0.019** |
| '적용' 첫 줄 (DT-56) | **step 0.005**, cubic-io 0.116 (13점) | 한 프레임 (item t, 48f) | **0.051 · 0.135** (렌더 변화가 작아(최대 차 0.6) 잡음 비중이 큼) |
| '적용' 카드 퇴장 (DT-56) | **step 0.025** (12점) | 컷 | 렌더 안 잼(같은 코드 경로 — 등장과 같음) |
| RC-11 줄(5.91초) | **어떤 모델로도 잘 안 맞음**: cubic-io 0.077(D 0.25), step 0.178 — 0.05초 사이 한 프레임 변화 두 번(밝기 232→226, 자막과 줄이 같이 바뀐 것으로 추정) | 한 프레임 | 0.191 · 0.479 (짝이 추정이라 오차가 커도 코드는 안 바꿈. 원자료 `curve_ref_slide_line1.csv`) |

- 결론: 고른 5개 기법의 레퍼런스 전환은 모두 컷·한 프레임이다(7구간 중 6구간 step 이 최선, 다음 모델보다 RMSE 2~60배 작음). 그래서 이번 효과에는 easing·spring 곡선을 넣지 않았다(넣으면 레퍼런스와 멀어짐). 렌더도 한 프레임 전환이 나온다(0.3 넘게 바뀐 프레임 1개 — 얼굴 영상이 움직이는 face 구간만 3개).
- 주기적 줌·움직임은 넣지 않았다. facecam 은 카메라 줌이 아니라 얼굴 원 자리 바꿈이고, 컷에서만 바뀌게 검사로 막는다.

### 1.2 언제 (말과의 시간차, 레퍼런스 받아쓰기)
- facecam big → 작게(DT-121): 65.38초 = "웹"(65.14) **+0.24초** / "브라우저를"(65.46) −0.08초 — "세 가지 방법" 설명을 끝내고 첫 방법(웹 브라우저) 실습 이름을 말하는 순간 = 실습 시작 컷. 권장: big 의 t1 = 실습 화면으로 넘어가는 컷(실습 이름을 말하기 시작한 직후).
- facecam left(DT-76): 33.37초 = "이게"(33.34) +0.03초, 앞 문장 "스크롤을 움직이는 거거든요" 끝 — 녹화 화면이 바뀌는 컷(짝은 추정). 권장: 녹화 속 오른쪽 아래에 읽을 것이 있는 화면으로 바뀌는 컷.
- slide navy(DT-56): 등장 85.43초 = "한국이라면"(85.20) **+0.23초**(컷), 첫 줄 86.90초 = "월"(86.82) **+0.08초**, 퇴장 93.83초 = 다음 꼭지 "4위는"(93.42) +0.41초. 권장: t0 = 적용을 말하는 첫 단어 직후 컷, item.t = 그 줄 첫 단어, t1 = 다음 꼭지 첫 단어 뒤 컷.
- slide light(RC-11): 줄 후보 5.91초 = "알려준"(4.44) +1.47초 / 7.34초 = "잘못된"(6.30) +1.04초(추정). 권장: item.t = 그 말을 다 한 직후(첫 단어 +1초 안팎). 근거 1편.
- pick(DT-108): 배지 화면 113.58초 = "뭐예요?"(113.20) +0.38초, "1번"(113.46) +0.12초 — 질문 직후 후보 화면 컷에 배지가 다 붙어 있고 그 뒤 번호를 센다. 권장: t0 = 후보 화면이 뜨는 컷(질문 직후), 번호마다 t 는 쓰지 않아도 된다.

## 2. 효과별 쓰는 곳·props·겹침 규칙

공통: 시각은 섹션 타임라인 초. 넘치거나 검사에 걸리면 렌더를 멈추고 무엇을 고칠지 알린다. 화면 글은 props.words(받아쓰기)에서 t ±3초 안에 말한 말만(Width.tsx `saidNear`). derive 가 `_style _bars _words _evs _clips`(facecam 은 `_style _evs _cuts`)를 붙인다. 겹침 검사는 Inset.tsx `clash`(같은 시간 0.05초 넘게). 자막 줄 높이는 rank·lens 와 같은 값(hook 345·intro/outro 250·body 210, 질문 바 +54).

### 2.1 facecam — 얼굴 원 자리 바꾸기 (Face.tsx + Wings FaceLayer·QBar)
- 쓰는 곳: body(화면 녹화 강의). `left` = 녹화 속 오른쪽 아래 버튼·글을 말하는 구간. `big` = 실습 전 "왜 하나" 설명 구간(화면을 읽을 필요 없음), 실습 화면 컷에서 끝.
- props: `{"type":"facecam","t0":30.2,"t1":41.0,"mode":"left"}` / `{"type":"facecam","t0":0,"t1":18.4,"mode":"big"}`
- 그리기: FaceLayer 가 프레임마다 `faceAt` 로 자리·크기를 정한다(효과 컴포넌트는 검사만). big 은 얼굴 원 층 바로 밑에 검정 50%(영상·가림·box 는 같이 어두워지고, 얼굴 원과 그 위 효과·자막·로고는 그대로. box 는 big 과 같은 시간 금지). 질문 바는 left 동안 얼굴 원 오른쪽(왼쪽 376)에서 시작, big 동안 끝까지.
- 검사: body 아님, mode, 1초 미만, **t0·t1 이 컷이 아님**(클립 경계·카메라 d 0 키·xfade 시작·구간 처음/끝, 1프레임 오차), 다른 facecam 겹침, big + 화면을 가리키는 효과(callout·lens·click·pick·marker·box·ring·scan·capture·capchip·keys·pip), left + 같은 시간 `side:'left'` 효과·income.

### 2.2 slide — 주제 슬라이드 / 적용 카드 (Slide.tsx + Wings Subs)
- 쓰는 곳: 강의·인터뷰(hook·intro·outro)에서 질문/주제를 바꾸며 근거 2~4줄 5~15초(light). 해외·남의 사례 뒤 "그럼 우리는?"(navy, `face:false`).
- props: `{"type":"slide","t0":3.9,"t1":12.3,"label":"인터뷰","title":"왜 공짜로 알려주나","items":[{"text":"알려준 척하면서","t":5.9}]}` / `{"type":"slide","t0":85.4,"t1":93.8,"theme":"navy","face":false,"title":"한국 적용","items":[{"text":"월 구독에 추가 크레딧","t":86.9}]}`
- 제목·label 은 편집 글(chapter 제목처럼), **줄은 말한 말 그대로**(saidNear). 흰 슬라이드 동안 말 자막은 검은 글씨(onPaper, canvas 와 같은 규칙). 창 = 카메라가 적용된 인물 화면 전체를 0.29배(Inset MainLayer).
- 검사: body(→ facecam big), 2~30초, theme, title 없음·44px 로도 한 줄 안 됨, label 10자, 줄 5개 넘음·말 안 한 줄·t 범위(t0~t1-0.3)·순서, 34px 로도 두 줄 넘음, 줄이 자막 줄까지, 질문 바·고지·가림·xfade 말고 같은 시간 효과 전부(화면 전체).

### 2.3 pick — 후보 번호 배지 (Pick.tsx)
- 쓰는 곳: 후보 2~9개(썸네일 시안·상품·숙소 사진)를 띄우고 시청자에게 고르게 할 때 2~6초. 후보 1개는 lens·callout, 누르는 순서는 click, 순위는 rank.
- props: `{"type":"pick","t0":113.5,"t1":115.9,"pts":[{"x":300,"y":420},{"x":760,"y":420},{"x":300,"y":800}]}` (x·y 원본 px, 카메라를 따라감, 번호는 순서대로 1부터. 선택 `t` = 그 번호를 말한 시각)
- 검사: 1~20초, pts 2~9·x·y, t 범위, 배지끼리 104px 안, 배지가 화면 밖·자막 줄(질문 바 포함)·**얼굴 원(body, facecam 반영)**에 걸림(그 배지가 나오는 시각·가운데·끝 카메라), 같은 시간 화면 덮는 효과(quad·define·canvas·blurfill·promptcard·split·titlecard·bumper·chapter·rank·toolmap·tier·punch·yearroll·slide)·다른 pick. click·lens 와는 같이 써도 된다(pick_click 정지 화면).

## 3. 시험 결과 (fx6/lab 에서 돌린 출력, `fx6/tests_out.txt`)

| 명령 | 출력 | 무엇을 보나 |
|---|---|---|
| `node tests/test_face.mjs` | `test_face ok 182 620 0.5` | 왼쪽 가운데 x 182(좌우 대칭), big 지름 620·어둡게 0.5, big 원 아래가 body 자막 줄(질문 바 포함) 위. 한 프레임 전환(t0 에 바뀌고 t1 에 원래 자리), 1프레임 오차 컷 통과, body·mode·1초·컷 아님·facecam 겹침·big+lens·left+왼쪽 패널·income → 멈춤, left+lens·오른쪽 패널 통과 |
| `node tests/test_pick.mjs` | `test_pick ok 104 9` | 배지 지름·최대 개수. 한 프레임에 나오고(번호별 t) t1 에 사라짐, 카메라 좌표, 오른쪽 아래 얼굴 원에 걸림 → facecam left 면 통과·왼쪽에 걸림, intro+질문 바 자막 줄 776, 화면 밖, 개수·겹침·x·y·t 범위·길이·tier 겹침 → 멈춤, click·lens 통과 |
| `node tests/test_slide.mjs` | `test_slide ok 64 353/439 515` | 제목 64px, 줄 위치 353·439, 창 (1300,515) 560x315(아래 = 자막 줄 830), 질문 바면 776, face:false 면 줄 폭 1680, 한 프레임에 한 줄씩. body·길이·title·한 줄 넘침·label·말 안 한 줄·t 범위·두 줄 넘침·theme·5줄·callout 겹침 → 멈춤, 질문 바·고지 통과, hook+질문 바 다섯 줄 → 자막 줄 멈춤 |

- 시험 편집기 `tsc --noEmit --strict --jsx react-jsx --moduleResolution bundler --module esnext --target es2022 --skipLibCheck src/index.ts` **exit 0** (마지막 수정 뒤). 일부러 넣은 타입 오류(`const fc: number = faceAt(…)`)는 TS2322·TS2339 로 잡힘.
- 시험은 fx5 와 같은 방식(순수 함수 블록만 잘라 Width·Inset(+Face) 블록과 합쳐 실행). 새 파일은 Wings 를 모듈 맨 위에서 값으로 쓰지 않는다(타입·렌더 때 부르는 함수만 — 5차의 순환 import 초기화 오류 피함). 렌더 1차부터 초기화 오류 없음.
- lab 의 Width·Inset 은 고치지 않았다(fx6/lab 사본과 바이트 같음).

## 4. 렌더 확인 (RENDER.lock, CUDA_VISIBLE_DEVICES=-1, Chrome gl=swangle = CPU)

- `fx6/run_stills.sh`(잠금 → 연속 프레임 `seq_cpu.mjs` → 정지 화면 `stills_cpu.mjs` 0.5~5.5초 6장), `fx6/run_reg.sh`(새 정지 화면 + 회귀). 로그: render1(19:26~19:32, 연속 5 + 정지 17구간), render2(19:35~19:45, face 3구간 다시 + 회귀 7구간 x 2판), render3(19:48~19:50, 68개판 회귀 4구간 다시 찍기), render4(19:51~19:55, pick 고친 뒤 6구간 + 연속). 잠금은 매번 스크립트/명령이 풀었다(20분 안).
- 일부러 틀린 6구간은 모두 뜻한 말로 멈춤: of_face_cut("2.5초는 컷이 아닙니다"), of_face_lens("facecam big … lens(1~2.5)"), of_pick_face("7번 … 얼굴 원에 걸립니다"), of_pick_close("1번과 2번 배지가 겹칩니다(104px …)"), of_slide_words("강의는 다 사기다"), of_slide_clash("callout(1~3)").
- 렌더를 보고 고친 것: ① big 동안 질문 바가 얼굴 원 자리(오른쪽 376)를 비워 둠 → big 이면 끝까지(left 면 왼쪽 376 비움). ② pick 배지를 지름 72 꽉 찬 빨강으로 했다가 비교 시트에서 레퍼런스가 지름 ≈104 고리 + 숫자(바탕 없음)인 것을 보고 바꿈(`ref/pick_big23.jpg` 다시 잼). ③ face_lens 시험 props 의 돋보기 자리가 문서 밖 흰 곳(1150,330) → (760,345)로(코드가 아니라 props 잘못). ④ Wings.tsx 를 파이썬으로 고치며 CRLF 가 LF 로 바뀌어 diff 가 파일 전체가 됨 → CRLF 로 되돌림(설치기 해시는 LF 로 맞춰 재므로 값은 같음).
- 눈으로 본 것(시트 `fx6/work/sheet_<구간>.jpg`, 묶음 `sheet_combo1.jpg`(pick_cam·pick_left·pick_click·face_lens)·`sheet_combo2.jpg`(slide_navy·slide_hook_qbar), `pick_zoom.jpg`, 비교 `fx6/compare_sheet.jpg`):
  - face_left: 2.5·3.5초 얼굴 원 왼쪽 아래, 질문 바가 원 오른쪽에서 시작, 4.5초(t1) 원래 자리. face_big: 화면 어둡게 + 가운데 큰 원, 자막·로고·질문 바 밝은 그대로, 3초 컷에서 원래 자리.
  - **얼굴 원 조합(5차 열린 항목)**: face_fact — factcheck 흑백이 얼굴 원(왼쪽으로 옮긴 것 포함)까지 흑백, 자막·배지는 컬러. face_lens — 얼굴 원 왼쪽 + 돋보기 2배 같이, 안 겹침. pick — 6번 배지가 얼굴 원 옆에서 안 걸림, pick_left — 얼굴 원이 왼쪽이면 오른쪽 끝(1750,750)에도 배지. pick_click — 배지 + 초록 클릭 원 같이. pick_cam — 카메라 1.15배 이동 중 배지가 사진 모서리를 따라감.
  - slide: 로고 밑 label·제목, 줄 한 프레임에 하나씩, 창 안 인물(카메라 그대로), 자막 검은 글씨 + 초록 강조, 질문 바 위. slide_navy: 남색 모눈·하늘색 제목·흰 줄, 자막 흰 글씨. slide_hook_qbar: 큰 hook 자막과 창(아래 681)이 안 겹침.
- 회귀(fxreg5 규칙): 5차 시험 props 7구간(lens_body·factcheck_body·income_hook_qbar·tier_hook_qbar·click·factcheck·income) × 6장을 68개판(base68)과 fx6 판으로 찍어 화소 비교(`regdiff.py`) → 42장 중 37장 같음, 5장이 최대 1~2단계 차(자막·숫자 글자 가장자리, 1,326~8,189화소). **68개판을 다시 찍어 68개판끼리 비교해도 같은 자리에 같은 크기 차(최대 1~2, 7장)** — fx6 쪽 5장의 차는 모두 이 잡음 범위·자리 안 → swangle 잡음, 회귀 없음. 단 body + 질문 바 구간(바가 바뀐 곳)은 5차 props 에 없어 새 face_* 정지 화면으로만 봤다.

## 5. 등록 방법 (메인 세션이 install_effects / wings-effects.patch 에 넣을 것 — 나는 안 고침)

- 새 파일 3개를 `effects/wings/` 와 설치 대상 `editor/src/wings/` 에: `Face.tsx Slide.tsx Pick.tsx` (원본 `fx6/i68/editor/src/wings/`, 시험 사본 `fx6/lab/effects/wings/` 와 바이트 같음. 줄바꿈 LF — lab 의 다른 효과 파일은 체크아웃이 CRLF). Slide·Pick 은 Inset 의 `clash`(Slide 는 `MainLayer` 도), Slide 는 Width 의 `fitLines·saidNear·textW`, Pick 은 Face 의 `faceAt` 을 쓴다.
- 시험 3개 `fx6/lab/tests/test_{face,pick,slide}.mjs` → `lab/tests/`. (`fx6/lab/effects/wings/{Width,Inset}.tsx` 는 lab 것과 같은 사본 — 옮기지 않는다.)
- Wings.tsx 변경 `fx6/wings_fx6.diff`(68개 설치본 sha256 `cea29264181b…` 대비 7곳, 25줄): ① import 3줄 ② FaceLayer 자리·크기 = `faceAt(t, p.events)` + big 어둡게 층 ③ Subs onPaper 에 light slide ④ QBar 가 `e._face` 로 left·big 일 때 자리 바꿈 ⑤ derive: `faceCuts`(컷 시각) 함수, body 질문 바에 `_face`, `slide·pick → {...e, _style, _bars, _words, _evs: [...p.events, ...add], _clips}`, `facecam → {...e, _style, _evs: p.events, _cuts}` ⑥ EVENT 에 3개 ⑦ ORDER 맨 앞 `'facecam'`(그리는 것 없음), `'tier'` 뒤 `'slide'`, `'click'` 뒤 `'pick'`. 결과 Wings.tsx sha256(LF) `69b4a4cc856694c1b72ce93ed57c864eca27f8836ffecad45e6840fc74b53935`(사본 `fx6/Wings.71.tsx`).
- install_effects.py: NEW 에 3개 파일, DONE 에 "facecam: FaceCam"·"slide: Slide"·"pick: Pick", 메시지 68 → 71개·새 파일 29 → 32개, OLD 에 68개판 Wings 해시(`cea29264181b2979399d0faa4cef7edaf20a863a48e577583ea4ec43fca9b644`) 추가(68개판 설치본이 올라가게). test_install_effects.py 로 예전 설치본 올리기 확인.
- plan_effects.py: 셋 다 자동 배치 대상 아님(facecam 은 컷·녹화 내용 판단, slide 줄은 받아쓰기에서 고르기, pick 은 좌표가 필요 — 편집 Claude 가). slide 는 화면 전체 배타(CENTER 와 같은 취급)로 다른 자동 효과와 같은 시간을 피하게 하면 좋다.
- EFFECTS.md 표에 2절 세 줄(효과 수 68 → 71, 새 파일 목록, 시험 안내), 조합 표에 "facecam left + 질문 바 = 바가 원 오른쪽에서", "factcheck + body 얼굴 원 = 원도 흑백". 다른 효과 쪽 clash 목록에는 새 type 을 넣지 않았다(새 효과 쪽이 멈춘다 — fx4·fx5 와 같은 방침). 단 **기존 효과는 facecam 을 모른다**: 예를 들어 body 에서 오른쪽 아래를 피하던 효과가 facecam left 구간에 왼쪽 아래에 있으면 facecam 이 `side:'left'`·income 만 잡는다(아래 6절).
- 기법 DB: DT-76·DT-121 → `effects/wings/Face.tsx (facecam)`, RC-11·DT-56 → `effects/wings/Slide.tsx (slide)`, DT-108 → `effects/wings/Pick.tsx (pick)`, doc = research/findings/2026-12-29_new_effects6.md.

## 6. 한계 · 확인 못 한 것

- 레퍼런스는 기법마다 1편, grid 칸(±12px)·컷 시트·frame_diff(160x90)만. 전환은 모두 한 프레임이라 곡선 모델은 step 만 맞았다. RC-11 줄 등장은 어떤 모델로도 잘 안 맞았고(cubic-io 0.077·step 0.178) 짝도 추정이다 — 원자료 `curve_ref_slide_line1.csv` 를 남김. DT-76 의 자리 바뀜 시각(33.37초)도 추정.
- facecam big 은 원이다(레퍼런스는 누끼 큰 인물). 얼굴 파일(clip.face)이 정사각 얼굴 잘라낸 영상이라는 가정(시험은 t.mp4 를 잘라 face.mp4 를 만들어 씀) — 실제 AI윙스 얼굴 파일로는 안 봤다. big 동안 얼굴 원 지름 620 은 얼굴 파일 해상도가 낮으면 흐리다(못 봄).
- facecam left 는 기존 효과의 '얼굴 원 피하기'를 모른다: 검사는 `side:'left'` 효과·income 만. 왼쪽 아래에 오는 다른 효과(예: 왼쪽에 둔 callout 라벨, typed 알약이 길 때)와 겹치는지는 검사하지 않는다 — 정지 화면으로 확인할 것.
- facecam t0·t1 은 컷만 허용한다(레퍼런스 근거). 컷이 없는 긴 녹화 한가운데서 자리를 바꾸려면 클립을 거기서 나눠야 한다(같은 원본을 이어 붙이면 화면은 그대로 — 시험 props 가 이렇게 함). 그러면 컷이 아닌데도 검사를 통과한다(얼굴이 뛰어 보임) — 막지 못한다.
- slide 의 창은 xfade 확대·디졸브를 따라 하지 않는다(MainLayer shortcut 그대로). 줄은 말한 말만이라 레퍼런스 DT-56 의 "월 구독 + 추가 크레딧" 같은 요약 표기는 못 쓴다("월 구독에 추가 크레딧"처럼 말한 그대로).
- pick 배지는 빨강 고리라 빨간 화면 위에서는 대비가 낮다(흰 테두리·번짐으로 보완, pick_zoom 1번). 후보가 배지 밑에 가려지는지(배지가 후보 안 글자를 덮는지)는 검사하지 않는다.
- 실제 출연자·강의 소재로는 안 했다(합성 시험 소재, words 는 시험용으로 만든 값). 소리는 듣지 않았다. GPU(기본 gl) 렌더는 안 봤다. xfade·split·B롤과의 조합, outro, body 에서 slide 대신 facecam big 을 쓴 실제 흐름은 시험하지 않았다. 시청 효과는 검증 전이다.
