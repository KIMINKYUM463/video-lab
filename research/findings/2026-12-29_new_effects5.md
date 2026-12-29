> 이 문서는: 2026-12-29 5차 효과(초안) — 기법 DB '분석 완료' 중 63개 효과로 안 되고 정보형 롱폼·강의·부업에 쓸 5개(tier·lens·click·income·factcheck)를 만든 기록. 레퍼런스에서 잰 값·움직임 곡선 맞추기와 렌더 재현 오차·props·겹침 규칙·시험·정지 화면·등록 방법 (fx5). lab 등록 전 초안이며 옮길 이름은 research/findings/2026-12-29_new_effects5.md.

## 0. 요약

| 순위 | ID | 효과 (type) | 파일 | 시험 (`node tests/…`) | 정지 화면 구간 (fx5/work/stills) |
|---|---|---|---|---|---|
| 1 | DT-58 | 부업 티어표 (`tier`) | `effects/wings/Tier.tsx` | `test_tier.mjs` | tier_empty(빈 표+제목), tier(앞 항목 + 카드), tier_hook_qbar(hook·질문 바·두 줄 이름), of_tier_words, of_tier_clash |
| 2 | DT-15 | 수입원 좌우 쌓기 + 합계 (`income`) | `effects/wings/Income.tsx` | `test_income.mjs` | income(5줄+합계+성과 고지), income_hook_qbar, of_income_words, of_income_clash |
| 3 | DT-30 | 원형 돋보기 (`lens`) | `effects/wings/Lens.tsx` | `test_lens.mjs` | lens, lens_cam(카메라 1.3배 이동 중), lens_body, of_lens_sub |
| 4 | DT-31 | 클릭 위치 초록 원 (`click`) | `effects/wings/Click.tsx` | `test_click.mjs` | click(3번 누름), click_cam(카메라 1.25배), of_click_close |
| 5 | DT-59 | 흑백 반론 구간 FACT CHECK (`factcheck`) | `effects/wings/FactCheck.tsx` | `test_factcheck.mjs` | factcheck(숫자 한 쌍·자막 컬러 유지), factcheck_body, of_fact_pip, of_fact_words |

- 기준 설치: `D:/video-lab-work/night1216/motion-camera/orig_v2/editor` 를 `fx5/i63/editor` 로 복사 → `python lab/scripts/install_effects.py fx5/i63` → "설치 완료: 화면 효과 63개". 효과 파일 26개(Wings.tsx 포함)가 `fxreg4/inst/i63` 와 바이트 같음, Wings.tsx sha256 929e26ab… 같음. 사용자 프로그램은 건드리지 않았다.
- 고른 기준: ① DB status '분석 완료' + implementation.code 비어 있음 ② 정보형 롱폼·강의·부업에서 자주 나오는 말에 바로 붙음(티어 매기기·수입원 나열·실습 클릭·작은 버튼·성과 뒤 반론) ③ 63개로 안 됨(EFFECTS.md·Wings.tsx EVENT 대조) ④ lab-work 에 grid·frame_diff·words 가 있어 잴 수 있음 ⑤ 일이 작음(Scan 의 돋보기·Inset 의 MainLayer·Cycle 의 SIDE_BUSY 를 그대로 씀).
- 대조해서 뺀 것: DT-84(머리말+알약 칩 — 기존 `chips` 와 같음), DT-29(누를 곳 테두리 — `callout` 주황 상자로 됨), DT-95(금액 읽기 알약 — 작고 화면 확인을 다시 안 한 기록, verified_by "프레임 다시 안 봄"), DT-16(영수증 — 움직임이 Gemini 설명만), DT-146(트리거→AI→결과 — `flow`·`ifthen` 으로 근사), DT-148(로드맵 주석 — 화살표 움직임 Gemini 설명만), DT-10·87(주간 칸 — 썸네일·플래너 소재 필요), DT-133(시도 장부 — `table` 로 됨, DB 에도 그렇게 적힘), RC-12(숫자 확대 — `capture` + box 로 근사), 촬영 계열(DT-13·35~39 등)·전환 계열(DT-68~71·137·140 — 장면 소재·촬영 필요).

## 1. 근거와 측정 (확인한 것 / 추정)

자료: `lab-work/<ID>/grid.jpg`(5초 간격 320x180 칸 → `fx5/big.py` 6배 + 100px 눈금, **±12px**), `frame_diff.csv`(160x90 회색 앞 프레임 차·20 넘게 바뀐 비율·평균 밝기, `fx5/fdiff.py`), `words.json`(`fx5/words_at.py`). 원본 영상은 이 PC 에 없다. 잘라 늘린 칸: `fx5/ref/*.jpg`. 비교 시트(레퍼런스 칸 | 우리 렌더): `fx5/compare_sheet.jpg`.

| 효과 | 레퍼런스(화면 확인) | 잰 값 (1920 기준 / frame_diff) | 우리 값 |
|---|---|---|---|
| tier | n-PsDYaTwvs 25·55·90·110초: 손그림 1~5티어 표, 항목 카드(그림 + 이름 + 'n티어') | 카드 ≈840x708 가운데. 카드 등장 **54.87·88.37·109.53초 세 번 모두 7프레임, 밝기 226→141**(표가 회색으로 + 카드), 2.7~2.9초 머문 뒤 9프레임 퇴장 | 종이색 판 + 표(로고 밑 200 ~ 자막 줄 위), 줄 색 5가지, 스티커(줄 높이 ×0.4 글), 카드 840x440(그림이 없어 1차 600 → 줄임), 판 어둡게 45%, 머무름 2.8초 |
| income | -SeZdscYF0s 15·20·25초: 인물 양옆 흰 글 + 검은 테두리 + 노란 번짐, 오른쪽 아래 '111만원' 위아래 빨간 띠 | 글자 높이 ≈80, 줄 간격 ≈160, 왼쪽 x 0~800·오른쪽 1200~1900, 합계 글자 ≈170. 항목은 **한 프레임**(면적 0.035~0.064, 밝기 +1.8~2.7 계단), 합계는 23.93~24.23초 10프레임(60fps 파일) | 위 230 부터 두 칸(780px) 번갈아, 글 64→36px, 줄 간격 ≤150, 합계 150→90px 기울임 + 빨간 띠 24px, 자막 줄 위. 항목 2프레임 팝 |
| lens | nEmYQ84JrUc 110초: Claude 화면 녹화 위 흰 테두리 원, 안은 버튼·커서가 크게 | 원 지름 ≈325(반지름 ≈160) at (1130,160). 106.80~107.10초 10프레임 면적 ≤0.040(= 원 넓이 0.039 → 원 등장), 112.43~112.77초 11프레임(퇴장) | 반지름 160(80~240), 배율 2(1.4~3), 흰 테두리 7px + 그림자, 원 안 = 인물(녹화) 영상 다시 그림(Scan 과 같은 MainLayer) |
| click | Tx7B_x8LG74 5·15·100초: 커서 끝 반투명 민트 원 | 지름 ≈100(15초 (1190,690), 100초 같은 크기). 원이 작아 frame_diff 로 움직임 못 잼 | 반지름 50, rgba(64,230,150,.42) 가장자리 흐림, 누를 때 0.9배 + 고리 0.45초 1.9배 |
| factcheck | ibKYbTFYx8Y 65~90초: 반론 구간 흑백 + 오른쪽 위 '짚고 갈 것 · FACT CHECK' + 양옆 아래 처음/지금 금액 | 칸 채도(|R−B| 평균) 65초 40.7 → **70·75·80·85초 0.3~0.6** → 90초 43.3. 알약 ≈455x50 at (1395,90). 흑백 시작 68.23초 컷(면적 0.78), 컬러 복귀 85.43초 컷(0.74), 숫자 한 쌍 74.00초 한 프레임(0.174) | 흑백 = backdrop-filter grayscale(1)(이 층 아래만), 한 프레임 켜고 끔, 배지 오른쪽 50·위 96(성과 고지 밑), 숫자 120→64px 두 개 같은 크기, 자막 줄 위 |

- 확인한 것: 위 크기·자리(칸 측정 ±12px), frame_diff 시각·면적·밝기·채도(전 프레임/칸 측정값), words 시각.
- 추정·못 본 것: lens 의 106.80초 변화가 '무료 플랜' 쪽 원 등장인지(면적이 원 넓이와 같다는 것만), click 두 번째 레퍼런스 FSCqkB6WHHc 5초 칸에는 초록 원이 안 보였다(DB 의 "5~10초" 는 이 칸으로 확인 못 함). tier 카드 그림(손그림 일러스트)은 만들지 않았다. income 은 DB 기록 "항목이 사라지고 합계만" 과 달리 25초 칸에 항목과 합계가 같이 보인다 → 항목을 남겼다. 조회수와의 관계는 보지 않았다(상관일 뿐).

### 1.1 움직임 곡선 — 레퍼런스 → 모델 → 렌더 (프레임별, `fit5.py` → `fit5_out.json`·`curve_ref_*.csv`, `compare5.py` → `compare5_out.json`·`curve_*_cmp.csv`)

진행률: 화면 넓은 변화는 밝기 (L−L0)/(L1−L0), 작은 요소(lens)는 앞 프레임 차 누적합/전체. 시작 s·길이 D 격자 탐색, 곡선 후보 linear·cubic-out·cubic-io·sine-io·bezier(.16,1,.3,1)·bezier(.2,.6,.2,1)·expo-out·spring(감쇠 6~30·강성 80~400, 질량 1). 렌더는 같은 잣대(160x90 회색, `measure.py` 식)로 CPU swangle 연속 프레임을 잰다.

| 움직임 | 레퍼런스 맞추기 (RMSE, 프레임 수) | 코드 모델 | 렌더 vs 레퍼런스 (프레임별 RMSE · 최대) |
|---|---|---|---|
| tier 카드 등장 | 3번 모두 **linear** 최선: 0.022(D 0.21)·0.025(0.20)·0.015(0.24), 다음 spring(10·100) 0.029~0.034, cubic-out 0.044~0.046 (7~8프레임) | 직선 0.23초 ^1.1 | 1차(직선 0.22초) **0.101**·0.159 → 보정 뒤 9프레임 **0.043·0.078**(109.5초 것), 0.023·0.052(54.9초), 0.042·0.074(88.4초) |
| tier 카드 퇴장 | linear 0.022(D 0.25), sine-io 0.028 (9프레임 — 퇴장 끝 밝기 243 > 카드 앞 226 이라 다른 화면으로 넘어가는 것이 섞였을 수 있음) | 직선 0.25초 | 9프레임 **0.039·0.059** |
| lens 등장 | spring(30·280) 0.005, **cubic-out 0.009(D 0.34)**, bezier(.2,.6,.2,1) 0.022 (10프레임) | cubic-out 0.36초 ^0.8 | 1차(cubic-out 0.34초) 0.070·0.127 → 보정 뒤 10프레임 **0.043·0.075** |
| lens 퇴장 | **sine-io 0.007(D 0.38)**, linear 0.018, spring(12·80) 0.022 (13프레임) | sine-io 0.39초 ^0.7 | 1차(sine-io 0.38초) 0.082·0.145 → 보정 뒤 13프레임 **0.020·0.047** |
| income 합계 등장 | spring(28·240) 0.019, **cubic-out 0.025(D 0.39)** (15프레임, 60fps 파일에서 안 바뀐 겹 프레임 뺌) | cubic-out 0.39초 | 12프레임 **0.030·0.075** |
| income 항목·factcheck 흑백·숫자 | 곡선 없음 — 한 프레임 변화(위 표) | 2프레임 팝 / 한 프레임 | 렌더 click_seq 처럼 길이만 맞춤(정지 화면 확인) |
| click | 못 잼(원이 작음, 레퍼런스는 녹화 프로그램 커서 강조) | 0.1초 나타남, 0.18초 눌림, 0.45초 고리 | 렌더 측정: 나타남 4프레임 면적 0, 눌림+고리 15프레임 면적 ≤0.13% (`curve_click.csv`) |

- "^1.1·^0.8·^0.7" 은 렌더 보정이다: 카드·원이 0.6~0.7배에서 커지고 투명도가 같이 변해 화면 변화량이 코드 진행률에 비례하지 않는다. 1차 렌더의 (코드 진행률 → 렌더 진행률) 관계를 표로 두고, 레퍼런스 곡선이 나오도록 지수·길이를 격자 탐색했다(예측 RMSE tier 0.024~0.028·lens 등장 0.009·퇴장 0.010). 다시 찍어 위 값이 나왔다. lens 등장은 예측(0.009)보다 크게 남았다(0.043) — 맞춘 시작 시각을 비교 때 옮기지 않은 탓으로 추정, 더 줄이지는 않았다.
- spring 이 최선인 곳(lens 등장·income 합계)도 감쇠가 격자 끝(28~30, 과감쇠)이라 cubic-out 과 같은 모양 → 더 단순한 cubic-out 을 썼다.
- 렌더 vs 코드 모델 값(compare5_out.json `render_vs_model`)은 같은 양이 아니어서(코드 = 보이는 정도, 렌더 = 화면 변화량) 참고만.

### 1.2 언제 (말과의 시간차, 레퍼런스 받아쓰기)
- tier: 카드 = 항목 이름 첫 단어 **+1.27초**("앱테크와" 53.60 → 54.87), **+1.37초**("당근" 87.00 → 88.37), **+1.37초**("PPT와" 108.16 → 109.53). 이름 끝 말과는 +0.23·+0.97·+0.03초. 권장: item.t = 이름을 다 말한 직후(첫 단어 +1.3초 안팎). 3번 같은 편.
- income: 항목 = 금액 단어와 +0.01·+0.23·+0.39·−0.28초, 마지막은 "6만원" −0.80초("파트너스로" −0.12초). 합계 = "111만원" **+1.17초**. 권장: item.t = 금액 단어 시작, total.t = 합계 금액 단어 시작(레퍼런스보다 이르게 — 늦은 합계는 말이 먼저 지나간다, 근거 1편).
- lens: 등장 106.80초 = "무료"(107.62) −0.82초, 퇴장 112.43초 = "설정"(112.54) −0.11초(다음 곳으로 넘어감). 짝은 추정. 권장: t0 = 그 곳 이름을 말하기 0.3~0.8초 앞.
- factcheck: 흑백 68.23초 = "짚고"(67.98) +0.25초(컷), 컬러 85.43초 = "한국이라면"(85.20) +0.23초(컷), 숫자 74.00초 = "메타"(74.10) −0.10초. 권장: t0·t1 = 반론 시작·끝 단어 근처의 컷.
- click: 못 잼(커서 강조). 권장: pts.t = 녹화 속 버튼이 바뀌는 프레임 또는 "누르고"를 말한 시각.
- 주기적 줌·움직임은 넣지 않았다(이번 효과에 카메라 줌 없음. lens 는 한 곳 확대이고 화면 전체 줌이 아니다).

## 2. 효과별 쓰는 곳·props·겹침 규칙

공통: 시각은 섹션 타임라인 초. 넘치거나 검사에 걸리면 렌더를 멈추고 무엇을 고칠지 알린다. 화면 글은 props.words(받아쓰기)에서 t ±3초 안에 말한 말만(Width.tsx `saidNear`). derive 가 `_style _bars _words _evs _clips` 를 붙인다. 겹침 검사는 Inset.tsx `clash`(같은 시간 0.05초 넘게). 자막 줄 높이는 rank 와 같은 값(hook 345·intro/outro 250·body 210, 질문 바 +54).

### 2.1 tier — 부업 티어표 (Tier.tsx)
- 쓰는 곳: 'AI 부업 n가지'를 티어로 매기는 강의·리스트형 롱폼. 빈 표 한 번, 항목을 매길 때마다 2~4초(앞 항목은 t 없이 다시 넣어 스티커로).
- props: `{"type":"tier","t0":53.5,"t1":58,"title":"AI 부업 티어","items":[{"name":"앱테크","tier":5,"t":54.9}]}` / 다음 회 `{"type":"tier","t0":87,"t1":91.5,"items":[{"name":"앱테크","tier":5},{"name":"당근 부업","tier":5,"t":88.4}]}` (선택 `n` 3~6, 기본 5)
- 검사: 2~15초, n 3~6, tier 1~n, 이름 말함(t 있는 항목은 t ±3초, 앞 항목은 섹션 받아쓰기 어디든), 시간 순·t0~t1-0.6, 스티커가 줄에 안 들어감, 카드 이름 96→52px 두 줄 넘침. 질문 바·고지·가림·xfade 말고 같은 시간 효과 전부 멈춤(화면 전체).

### 2.2 income — 수입원 좌우 쌓기 + 합계 (Income.tsx)
- 쓰는 곳: "조회수로 28만, 광고로 60만 … 총 111만 원"처럼 수입원 나열 + 합계 한 번 5~12초. 비용 합계는 pile, 비교만은 bars, 한두 줄 덧셈은 sumtype.
- props: `{"type":"income","t0":12,"t1":26,"items":[{"label":"조회수 수익","amount":"28만원","t":12.5},{"label":"광고 영상","amount":"60만원","t":14.9}],"total":{"text":"111만원","t":22.8}}` (선택 `side` 첫 항목 쪽)
- 금액·라벨·합계는 말한 글 그대로(라벨과 금액을 따로 검사 — "조회수 수익으로 28만원" 처럼 사이에 조사가 있어도 됨). 합계는 더하지 않는다(말한 합계가 반올림·내림일 수 있음 — 레퍼런스도 "내림" 이라고 말함).
- 검사: 3~15초, 항목 2~6·시간 순, 금액에 숫자, 말한 말, 36px 로도 칸(780) 넘침, total.t 범위, 합계가 안 들어감, SIDE_BUSY + income 과 같은 시간이면 멈춤. 성과 고지는 disclaimer 켠 섹션에서 자동(income·income_hook_qbar 에서 확인).

### 2.3 lens — 원형 돋보기 (Lens.tsx)
- 쓰는 곳: 실습 강의에서 작은 UI 한 곳("여기 왼쪽 위 버튼") 1~3초. 넓은 영역은 zone_zoom, 긴 문단은 capture lift.
- props: `{"type":"lens","t0":106.8,"t1":112.5,"x":1080,"y":70,"r":160,"zoom":2}` (x·y 원본 px, 카메라를 따라감)
- 검사: x·y, 1~8초, r 80~240, zoom 1.4~3, 원이 t0·가운데·t1 카메라로 화면 밖 또는 자막 줄(질문 바 포함)에 걸림, 같은 시간 scan·다른 lens·화면 덮는 효과(SCAN_BUSY + tier·rank·toolmap). 원 안은 영상만 확대(위 효과·자막은 확대 안 됨). 가림(redact) 아래 영상을 다시 그리므로 가린 곳에 두지 않는다(검사 없음).

### 2.4 click — 클릭 위치 원 (Click.tsx)
- 쓰는 곳: 설치·설정·가입 실습에서 누르는 순서. 녹화 프로그램 커서 강조가 이미 켜진 녹화에는 쓰지 않는다(원 두 개).
- props: `{"type":"click","t0":20,"t1":26,"pts":[{"t":21.2,"x":1190,"y":690},{"t":23.9,"x":720,"y":540}]}`
- 커서 경로는 모르므로 점 사이를 움직이지 않는다(지어낸 경로 금지): 점마다 t−0.25 에 나타나 다음 점 앞에서 사라짐.
- 검사: 0.6~20초, 점 1~8·t0+0.25~t1−0.1·0.3초 넘게 띄움, 점이 화면 밖(카메라), 같은 시간 click·화면 덮는 효과.

### 2.5 factcheck — 흑백 반론 구간 (FactCheck.tsx)
- 쓰는 곳: 성과 뒤 광고비·구독료·들인 시간·위험을 짚는 구간 한 번 5~20초. 색을 봐야 하는 실습 화면에는 쓰지 않는다.
- props: `{"type":"factcheck","t0":68.2,"t1":85.4,"label":"짚고 갈 게","pair":{"t":74.0,"a":{"label":"처음","value":"200달러"},"b":{"label":"지금 광고비","value":"4,200만 원"}}}` (label·pair 선택)
- 흑백은 ORDER 맨 앞(가림 바로 뒤)이라 영상·가림·얼굴 원·B롤만 흑백, 자막·로고·다른 효과는 컬러(factcheck 정지 화면: 자막 노란 강조 그대로).
- 검사: 2~40초, label·pair 말한 말, pair.t 범위, 숫자 64px 로도 칸 넘침, 같은 시간 화면 덮는 효과·오른쪽 위(pip·brand·step·timecall)·pair 가 있으면 아래 줄 효과(sumtype·typed·ifthen·scorebar·teaser·income·bigtype·hookline).

## 3. 시험 결과 (fx5/lab 에서 돌린 출력, `fx5/tests_out.txt`)

| 명령 | 출력 | 무엇을 보나 |
|---|---|---|
| `node tests/test_tier.mjs` | `test_tier ok 110.1 40 96 2 80.3` | 줄 높이 110.1(intro, 아래 830), 스티커 40px, 카드 이름 96px 두 줄, hook+질문 바 줄 80.3. 스티커 왼쪽부터 안 겹침, 카드 시각(직선 0.23초^1.1, 다음 카드에서 0.25초 퇴장, 2.8초 머묾), 6티어·hook·질문 바도 줄 64 이상, 말·tier·n·순서·넘침·tip 겹침 → 멈춤 |
| `node tests/test_lens.mjs` | `test_lens ok 160 2 0.36 0.39` | 기본 반지름·배율·곡선 길이. 카메라 좌표, 화면 밖·자막 줄(질문 바 +54), 등장 cubic-out^0.8 절반 시각·퇴장 sine-io^0.7, scan·lens·tier 겹침 → 멈춤, callout 은 통과 |
| `node tests/test_click.mjs` | `test_click ok 50 0.25 0.45 1.9` | 점마다 보이는 구간·눌림 배율·고리 진행, 카메라 좌표·화면 밖, 점 개수·간격·범위·canvas 겹침 → 멈춤, lens·callout 통과 |
| `node tests/test_income.mjs` | `test_income ok 112.83333333333333 62/62/62/62/62 150 579 63` | 줄 간격 112.8, 글 62px, 합계 150px at y 579, hook+질문 바 63px(합계 작아짐). 왼·오 번갈아, 마지막 줄이 합계 위, 2프레임 팝·cubic-out 0.39초, 말 안 한 합계·라벨·숫자 없음·순서·넘침·bars 겹침 → 멈춤 |
| `node tests/test_factcheck.mjs` | `test_factcheck ok 120 643 120/120` | 숫자 120px 같은 크기, 위 643(아래 = 자막 줄 830), 한 프레임 켜짐, pair 없으면 아래 줄 효과 통과, pip·tier·sumtype 겹침·말 안 한 숫자·label → 멈춤 |

- 시험 편집기 `tsc --noEmit --strict --jsx react-jsx --moduleResolution bundler --module esnext --target es2022 --skipLibCheck src/index.ts` exit 0 (마지막 수정 뒤). 일부러 넣은 타입 오류는 exit 2 로 잡힘(검사가 도는지 확인).
- 시험은 fx4 와 같은 방식(순수 함수 블록만 잘라 Width·Inset(+Cycle·Scan) 블록과 합쳐 실행). lab 의 Width·Inset·Cycle·Scan 은 고치지 않았다(fx5/lab 사본과 바이트 같음).

## 4. 렌더 확인 (RENDER.lock, CUDA_VISIBLE_DEVICES=-1, Chrome gl=swangle = CPU)

- `fx5/run_stills.sh`(잠금 → 연속 프레임 `seq_cpu.mjs` → 정지 화면 `stills_cpu.mjs` 0.5~5.5초 6장). 로그: render1(16:28, 전부 실패 — 아래), render2(16:31~16:43, 연속 4 + 정지 20구간), render3(16:45~16:49, tier·income 고친 뒤 4구간 + 연속 2), render4(16:50~16:52, 퇴장 연속 2), render5(16:54~16:56, lens 퇴장 고친 뒤). 잠금은 매번 스크립트가 풀었다.
- 일부러 틀린 8구간은 모두 뜻한 말로 멈춤: of_tier_words("블로그 체험단"), of_tier_clash("tip(1~3)"), of_income_words("120만원"), of_income_clash("bars(2~5)"), of_lens_sub("원 아래(920)가 자막 줄(830)"), of_click_close("0.3초 넘게"), of_fact_pip("pip(1~4)"), of_fact_words("3억 원").
- 렌더를 보고 고친 것: ① 1차 렌더 전부 "Cannot access 'outline' before initialization" — Income.tsx 가 모듈 맨 위에서 Wings 의 outline 을 불러 순환 import 초기화 오류 → 함수로 바꿈. ② tier 카드 840x600 은 그림이 없어 위아래가 빔 → 440. ③ income 노란 번짐 22px 한 겹은 거의 안 보임(레퍼런스는 뚜렷) → 세 겹. ④ tier·lens 곡선 보정(1.1 절). ⑤ tier_hook_qbar props 의 t 가 받아쓰기 ±3초 밖(시험 props 잘못) → 고침.
- 눈으로 본 것(시트 `fx5/work/sheet_<구간>.jpg`, 묶음 `sheet_combo1.jpg`·`sheet_combo2.jpg`, 비교 `fx5/compare_sheet.jpg`): tier(앞 항목 스티커, 카드 등장 때 판 회색, 퇴장 뒤 새 스티커), tier_empty(제목 로고 밑), tier_hook_qbar(줄 낮아짐, 두 줄 이름 카드, 질문 바·큰 자막과 안 겹침), income(왼·오 번갈아, 합계 빨간 띠, 성과 고지 오른쪽 위), income_hook_qbar(4줄 + 합계가 큰 자막 위), lens(‘전문가’ 2배), lens_cam(카메라 1.3배 이동 중에도 같은 글자 확대), lens_body, click·click_cam(점 셋, 카메라 따라감), factcheck(인물 흑백·자막 노란 강조 컬러 그대로·배지 고지 밑·숫자 한 쌍), factcheck_body. 자막·로고·질문 바와 겹친 곳 없음.
- body 구간의 얼굴 원은 시험 소재(screen.mp4)에 얼굴 클립이 없어 정지 화면에 안 나왔다 → factcheck 가 얼굴 원을 흑백으로 만드는지, lens·click 이 얼굴 원과 겹칠 때는 못 봤다.
- 회귀: 기존 63개 효과의 코드·순서는 그대로(Wings.tsx 변경은 아래 4곳뿐). 기존 효과 렌더 비교는 하지 않았다 — 하면 fxreg4 규칙대로 swangle 1px 가장자리 1~6단계 차이는 다시 찍어 확인한다.

## 5. 등록 방법 (메인 세션이 install_effects / wings-effects.patch 에 넣을 것 — 나는 안 고침)

- 새 파일 5개를 `effects/wings/` 와 설치 대상 `editor/src/wings/` 에: `Tier.tsx Lens.tsx Click.tsx Income.tsx FactCheck.tsx` (원본 `fx5/i63/editor/src/wings/`, 시험 사본 `fx5/lab/effects/wings/` 와 바이트 같음). Lens 는 Scan 의 `SCAN_BUSY`·Inset 의 `MainLayer` 를, Income 은 Cycle 의 `SIDE_BUSY` 를, 다섯 다 Inset 의 `clash` 를 쓴다. Tier·Income·FactCheck 는 Width 를 쓴다.
- 시험 5개 `fx5/lab/tests/test_{tier,lens,click,income,factcheck}.mjs` → `lab/tests/`. (`fx5/lab/effects/wings/{Width,Inset,Cycle,Scan}.tsx` 는 lab 것과 같은 사본 — 옮기지 않는다.)
- Wings.tsx 변경 `fx5/wings_fx5.diff`(63개 설치본 sha256 929e26ab… 대비 4곳): import 5줄, derive 에 `tier·lens·click·income·factcheck → {...e, _style, _bars, _words: o.words, _evs: [...p.events, ...add], _clips: clips}`, EVENT 에 5개, ORDER 에 `'redact'` 뒤 `'factcheck'`(흑백은 이 층 아래에만 걸리므로 맨 앞), `'toolmap'` 뒤 `'tier'`, `'scan'` 뒤 `'lens','click'`, `'pile'` 뒤 `'income'`.
- install_effects.py: NEW 에 5개 파일, DONE 에 "tier: Tier"·"lens: Lens"·"click: Click"·"income: Income"·"factcheck: FactCheck", 메시지 63 → 68개·새 파일 24 → 29개, OLD 에 63개판 Wings 해시(929e26aba6c4…) 추가(63개판 설치본이 올라가게). test_install_effects.py 로 예전 설치본 올리기 확인.
- plan_effects.py: income 은 PANELS(머리 양옆을 씀, 같은 시간 하나), tier 는 CENTER(화면 전체 배타), lens·click·factcheck 는 자동 배치 대상 아님(좌표·컷·반론 판단은 사람/편집 Claude 가). factcheck 는 pip(오른쪽 위)와 같은 시간 금지를 효과가 직접 멈춘다.
- EFFECTS.md 표에 2절 다섯 줄(효과 수 63 → 68, 새 파일 목록, 시험 안내). 다른 효과 쪽 clash 목록에는 새 type 을 넣지 않았다(새 효과 쪽이 멈추므로 같은 시간 겹침은 잡힌다 — fx4 와 같은 방침).

## 6. 한계 · 확인 못 한 것

- 레퍼런스는 효과마다 1편(tier 는 같은 편 안 3번), grid 칸(±12px)과 frame_diff(160x90)만. click 은 곡선을 못 잼, income 항목·factcheck 는 한 프레임 변화라 곡선이 없다.
- tier 카드에 항목 그림이 없다(레퍼런스는 손그림 일러스트가 카드의 3/4). 이름만으로 덜 풍부하다. tier 는 화면 전체라 출연자가 안 보인다 — 2~4초 권장.
- lens 원 안은 인물(녹화) 영상만 확대한다(callout 등 위 효과는 안 확대). 개인정보 가림 아래 영상을 다시 그리므로 가린 곳 위에 두면 가린 것이 보인다 — 검사하지 않는다(Scan 과 같은 한계).
- click 은 누르는 곳만 표시하고 커서를 따라가지 않는다(레퍼런스와 다름). 녹화 프로그램 커서 강조가 더 정확하다.
- factcheck 흑백은 backdrop-filter 로 한다 — CPU swangle 렌더에서 됨을 확인, GPU(기본 gl) 렌더는 확인 안 함. 흑백 전환은 한 프레임이라 컷이 아닌 곳에 두면 갑자기 바뀐다(레퍼런스는 컷).
- income 합계는 항목 합과 맞는지 검사하지 않는다(말한 글 그대로). 단위가 섞인 금액은 검사하지 않는다.
- 실제 출연자·강의 소재로는 안 했다(합성 시험 소재, words 는 시험용으로 만든 값). 소리는 듣지 않았다. body 얼굴 원과의 조합, xfade·split·B롤과의 조합은 시험하지 않았다. 시청 효과는 검증 전이다.
