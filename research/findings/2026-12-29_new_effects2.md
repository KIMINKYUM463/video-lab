> 이 문서는: 2026-12-29 기법 백로그(DT-133~163, 12-23 백로그)에서 누끼·촬영 없이 되고 기존 47개 효과로 안 되는 것 6개를 새 효과로 만든 기록이다 — 쓰는 곳·props·타이밍·넘침 처리·시험·정지 화면·겹침 확인·움직임 곡선 오차·등록 방법 (fx2, 2026-12-29).

## 0. 요약

| 순위 | ID | 효과 (type) | 파일 | 시험 (`node tests/…`) | 정지 화면 구간 |
|---|---|---|---|---|---|
| 1 | DT-147 | 가시 테두리 만화 말풍선 — 인터뷰 놀람·반박 한 문장 (`burst`) | `effects/wings/Burst.tsx` | `test_burst.mjs` | burst, burst_long, burst_zoom, burst_corner, burst_qbar, burst_body, of_burst_face/subs/words |
| 2 | DT-156 | 펀치라인 순간 암전 + 아래 연기 + 붉은 한마디 (`punch`) | `Burst.tsx` | `test_burst.mjs` | punch, punch_hook, punch_qbar, of_punch_long |
| 3 | DT-153 | 매달린 가격표 태그 (`pricetag`, Looks 6 테마) | `effects/wings/Tag.tsx` | `test_tag.mjs` | tag, tag_card, tag_pin, tag_photo, tag_key, tag_hook_dim, tag_disc(_none/_ctrl), of_tag_price |
| 4 | DT-160 | 연도 숫자 역주행 (`yearroll`) | `effects/wings/Recall.tsx` | `test_recall.mjs` | year, year_black, of_year_words |
| 5 | DT-136 | 검은 화면 용어 정의 카드 (`define`) | `Recall.tsx` | `test_recall.mjs` | define, define_long, of_define_time |
| 6 | DT-151 | 말한 숫자를 따라 그려지는 네온 성장 곡선 (`growth`) | `effects/wings/Growth.tsx` | `test_growth.mjs` | growth, growth_cmp_body, of_growth_words |
| 공통 | — | 글 폭 측정표·줄 맞춤·"말한 말인가" 검사 (순수 함수) | `effects/wings/Width.tsx` | 위 4개가 함께 씀 | — |

- 겹침 조합: combo_burst_name(말풍선+이름표+질문 바), combo_year_title(연도+장 제목), combo_punch_money(암전+금액 효과+성과 고지), tag_disc_ctrl(가격표+금액 효과+성과 고지).
- 만들지 않은 것: DT-95 '약 ○억 원' 알약은 기존 `bigtype` 글 + `sub` 로 된다고 판단(새 효과 불필요). DT-162(인물 뒤 대형 글자)는 누끼가 필요해 제외.
- 작업 폴더: `D:/video-lab-work/night1229/fx2/` — 시험 편집기 `ed/`(night1229/fxreg 47개 설치본 복사, node_modules 는 night1216/motion-camera 교차점), props `make_props.py` → `work/build/<구간>/props.json`, 렌더 `run_stills.sh`(RENDER.lock), 시트 `sheet.py` → `work/sheet_<구간>.jpg`, 곡선 `measure.py` → `curve_burst.csv`·`curve_tag.csv`.

## 1. 근거와 측정 (확인한 것 / 추정)

원본 영상은 이 PC 에 없다. 측정은 `lab-work/<ID>/grid.jpg`(5초 간격 320x180 칸)의 칸을 1920x1080 로 6배 늘려 잰 값이라 **±12px 안팎 오차**. 잘라 늘린 그림: `D:/video-lab-work/night1229/fx2/ref/`. 표본은 효과마다 1편. **움직임(팝·떨어짐·굴러감·그려짐)의 시간은 레퍼런스에서 재지 못했다**(5초 간격 칸뿐, 설명은 Gemini) → 아래 스프링·곡선 값은 우리가 정한 값이고, 4절의 오차는 "코드가 정한 곡선대로 화면이 움직이는가"이지 "레퍼런스와 같은가"가 아니다.

| 효과 | 본 칸 | 잰 값 (1920 기준) | 우리 값 |
|---|---|---|---|
| burst | rTxueIchMFs 15초, 85초 (`rTxu_15/85.png`, 10~90초 9칸) | 15초 ≈500x320·글자 ≈50px 2줄, 85초 ≈600x370·≈48px 3줄. 말풍선은 얼굴 옆·아래, 그 시간 말 자막 없음, 꼬리 가시가 입 쪽 | 글 60→40px(Pretendard 800), 줄 폭 420 먼저·안 되면 620, 3줄까지. 타원 rx = 줄 폭/2·√2 + 24(최소 150), 가시 34~80px, 꼬리 130px. "이걸 왜 갖고 오냐고!" → 2줄 442x260(가시 제외) |
| punch | ZZQBz17iDKk 30·35초 | 붉은 글자 높이 ≈100px, 글자 사이 넓음, 아래 끝 y≈980, 배경 어둡고 채도 낮음, 아래 회색 연기 | 100→60px 한 줄 폭 1640, 글자 사이 0.06em, 아래에서 110(hook 130), 배경 saturate .3·brightness .36 |
| pricetag | tjnX8xIIu6A 45·50초 | 태그 ≈850x573, 지붕 ≈68, 구멍 지름 ≈40(지붕 끝 63 아래), 띠 ≈435x82·글자 ≈44, 값 글자 높이 ≈175(≈200px 글꼴), 아래 글 ≈48, 기간 줄 ≈44(y≈845) | 860x580, 지붕 68, 구멍 r20 at 63, 띠 44→30, 값 210→110, 아래 글 48→32, 기간 줄 40→28(태그 아래 40) |
| yearroll | USGud2cinco 20·25초 | 야간 도로 B롤 가운데 흰 "2022" 글자 높이 ≈80px | 150px 글꼴(글자 높이 ≈108), 가운데 y 470, 노란 밑줄 + 아래 라벨 46→30 |
| define | FPCZKsCIHWc 5·10초 | 검은 화면 가운데 명조 흰 용어 ≈60px, 회색 정의 3줄 ≈34px·줄 간격 ≈57 | 바탕 굵게 64→44, 정의 38→28·줄 높이 1.65(38px → 63), 5줄까지 |
| growth | vOBKA8n15vg 10·15초 | 검은 화면, 연두 네온 곡선이 가파르게 오름, 회색 비교선 2개, 끝점 연두 알약 | 옆 패널 760 폭(top 170), 연두 #A8F03A, 회색 점선 비교선 1개, 알약 34→24 |

- 글 폭: `Width.tsx` 의 표는 fontTools 로 잰 글리프 폭(2026-12-29_propsqc_fonts.md 와 같은 방법, `fx2/bin/widths.py` → `widths.json`). Pretendard Black ASCII 자마다·한글 0.864em, 바탕 한글 1.0em(+굵게 0.0131em), 이모지 1.373em. 800 굵기도 Black 표로 재므로 실제보다 조금 넓게 잰다(안전한 쪽).
- "말한 말인가": `saidNear(text, t0, t1, words, 3)` — props.words(받아쓰기 단어)를 t0-3 ~ t1+3 초에서 이어 붙여 띄어쓰기·문장부호를 뺀 뒤 포함 여부. growth 는 자막 조각도 인정(Myth 규칙과 같음).

## 2. 효과별 쓰는 곳·props·타이밍·넘침

공통: 시각은 섹션 타임라인 초. 넘치면 글자를 줄이고, 최소 크기로도 안 되면 **렌더를 멈추고 무엇을 고칠지** 알린다. derive 가 `_style`(intro/hook/body) `_bars`(질문 바) `_subs` `_words` 를 붙인다.

### 2.1 burst — 가시 말풍선 (Burst.tsx)
- 쓰는 곳: 인터뷰에서 출연자가 놀라거나 반박하는 한 문장("이걸 왜 갖고 오냐고!", "월 300이요? 말도 안 돼요"). 한 편 2~4번.
- 안 쓰는 곳: 평범한 설명 문장, 그 시간에 말 자막이 나오는 구간(같은 말이 두 번 → 멈춤), 말하지 않은 편집자 말(→ 멈춤).
- props: `{"type":"burst","t0":15.2,"t1":17.4,"text":"이걸 왜 갖고 오냐고!","ax":935,"ay":405}`
  - `ax,ay` = 입 위치(원본 px). 카메라 확대·이동을 따라간다. `face`(얼굴 반지름 원본 px, 기본 180), `side`(left/right, 없으면 넓은 쪽), `dy`(입보다 아래로, 기본 40). `ax` 가 없으면 위쪽 모서리(화면 녹화 위 반응).
- 자리: 얼굴 원(입에서 50 위 가운데, 반지름 face·배율) 옆 넓은 쪽에 붙이고 화면 안(40~1880, 로고 아래, 질문 바 위, body 얼굴 원 밖)으로 민다. 밀린 말풍선이 얼굴 원을 덮으면 멈춤. 가시는 얼굴 원 10px 앞까지만 뻗는다. **쪽은 떠 있는 동안 바꾸지 않는다**(t0·t1·카메라 키 시각 모두 되는 쪽, 1차 정지 화면 burst_zoom 에서 확대 뒤 반대편으로 뛴 것을 고침).
- 타이밍: 스프링 팝(감쇠 16·강성 400·질량 0.6 — 0.10초에 다 커지고 최고 1.146배, 0.37초에 멈춤), 배율 0.3→1, 회전 ±8°→0, 축은 입 쪽 타원 끝. 퇴장 0.18초(0.82배로 줄며 사라짐). 0.8~6초.

### 2.2 punch — 암전 + 연기 + 붉은 한마디 (Burst.tsx)
- 쓰는 곳: 인터뷰 질문자가 찌르는 한마디("그래서 얻는 게 뭐예요?"), 출연자 반전 한 줄. 한 편 1~2번.
- 안 쓰는 곳: 정보 문장, 성과·금액 강조(→ numswap·bigtype), 말 자막이 나오는 구간(멈춤).
- props: `{"type":"punch","t0":33.1,"t1":35.4,"text":"그래서 얻는 게 뭐예요?","tw":33.3}` (`tw` = 그 말 시작, 기본 t0+0.2)
- 타이밍: 배경 0.18초에 어두워짐, 연기 9덩이 0.9초에 걸쳐 차오름, 글은 tw 부터 0.3초 등장(ease-out), 끝 0.08초 컷. 1~5초.
- 넘침: 100→60px 한 줄 1640. 안 되면 멈춤(of_punch_long). 질문 바가 있으면 바 위로 올림(punch_qbar).

### 2.3 pricetag — 매달린 가격표 (Tag.tsx)
- 쓰는 곳: 여행·쇼핑 판매 안내(할인·특가·쿠폰), 강의 수강 혜택 고지. Looks 의 mint/pass/card/pin/photo/key 테마 색.
- 안 쓰는 곳: 수익 성과 숫자(→ numswap, 성과 고지 필요), 한 화면 2개.
- props: `{"type":"pricetag","t0":45,"t1":51,"label":"BLACK FRIDAY","price":"-1만원","sub":"모든 템플릿","note":{"text":"11.23(월) - 12.2(수) 기간 한정 할인","t":46.5},"look":"mint","bg":"black"}`
- 타이밍: 스프링 떨어짐(감쇠 16·강성 140 — 0.27초에 0.98, 최고 1.056, 0.57초에 멈춤) + 흔들림 `7°·e^(−dt)·sin(2π·dt/1.6) + 0.8°·sin(2π·dt/3.4)`(dt = 떨어진 지 0.2초 뒤부터), 축 = 화면 맨 위 끈 끝. 기간 줄은 note.t 에 페이드. 끝 0.35초 위로 올라감. 2.5~10초.
- 넘침: 값 210→110 한 줄 720 안, 띠·아래 글·기간 줄도 각자 최소 크기, 세로로 태그 안에 들어가는지. 안 되면 멈춤(of_tag_price).
- 성과 고지: pricetag 만으로는 고지를 띄우지 않는다(판매 가격이지 성과가 아님). 고지는 가격표·암전·연도 효과보다 위에 그린다(ORDER).

### 2.4 yearroll — 연도 역주행 (Recall.tsx)
- 쓰는 곳: "제가 2019년에 처음…"처럼 과거로 들어가는 첫 문장. 한 편 1~2번.
- props: `{"type":"yearroll","t0":25,"t1":27.5,"from":2026,"to":2019,"label":"처음 부업을 시작한 해","bg":"dim"}`
- 타이밍: tr(기본 t0+min(1.3, 0.55·길이))까지 cubic-bezier(.2,.6,.2,1)로 숫자가 굴러간다(12칸 넘으면 13칸으로 솎음), 속도만큼 세로 흐림, 멈출 때 튕김 + 노란 밑줄, 라벨. 1.2~5초.
- 검사: to 연도를 ±3초 안에 "2019" 또는 "19년"으로 말했는지(of_year_words), 60년 넘는 차이·같은 연도는 멈춤.

### 2.5 define — 용어 정의 카드 (Recall.tsx)
- 쓰는 곳: 인터뷰·강의 시작 전에 오해 많은 용어를 한 번 정의. 화면을 다 가리므로 본편 중간에는 안 씀.
- props: `{"type":"define","t0":0,"t1":7,"term":"어필리에이트 마케팅","en":"Affiliate","text":"…","hi":["수수료"],"src":"표준국어대사전"}`
- 타이밍: 용어 0.6초 페이드, 정의 줄이 t0+0.9 부터 0.35초 간격. 읽을 시간 1.5초 + 글자 수 ÷ 12초 이상, 15초 이하. 모자라면 멈춤(1차 렌더 define·define_long 이 4초 구간이라 실제로 멈춤 → 6초로 늘려 다시 렌더).

### 2.6 growth — 네온 성장 곡선 (Growth.tsx)
- 쓰는 곳: 출연자가 시점마다 숫자를 말할 때("첫 달 0원, 석 달째 100만 원, 1년 뒤 1,000만 원"). 비교는 말로 비교했을 때만(`cmp`).
- 안 쓰는 곳: 전후 두 숫자(→ numswap), 높낮이만(→ bars), 말하지 않은 중간값.
- props: Growth.tsx 머리 주석의 사용 예. 점마다 `t` 에 그 점까지 선이 0.5초에 이어진다. 얼굴 반대쪽 옆 패널(폭 760), 아래 끝은 style 마다(intro 840, hook 690, body 오른쪽 680).
- 검사: 점 위 글이 말한 금액인지(of_growth_words: 말 "100만 원" 인데 v 150 → "150만 원" 은 말 안 함 → 멈춤), 2~6점, 시간 순, 글 34→22, 그래프 높이 200 이상.

## 3. 시험 결과 (실제로 돌린 출력)

| 명령 (lab 폴더에서) | 출력 | 무엇을 보나 |
|---|---|---|
| `node tests/test_burst.mjs` | `test_burst ok 60 442x260 49 3 85` | 글 60px·말풍선 442x260, 긴 글 49px 3줄, 가시 최소 간격 85 등. 얼굴 덮음·자막 겹침·말 안 한 글·카메라 3배 확대 → 멈춤, 1.2배는 통과. 쪽 고정(burstSide): 확대 뒤만 보면 왼쪽이 넓어도 처음 쪽(오른쪽) 유지 |
| `node tests/test_tag.mjs` | `test_tag ok 210 44 48 40 139 407 427 5.31` | 값 210·띠 44·아래 48·기간 40px, 세로 사용 407/427px, 흔들림 최대 5.31° |
| `node tests/test_recall.mjs` | `test_recall ok 1.50 13 0.91 64 38 2 5.0 38 5` | 기본 멈춤 1.50초, 칸 13, 굴림 곡선, 용어 64·정의 38px 2줄, 긴 정의 5줄. 정의 중 말 자막 → 멈춤(추가) |
| `node tests/test_growth.mjs` | `test_growth ok 34 28 331 25 291 258 147` | 값 34·시점 28px, 그래프 높이 331(알약 있음), 6점 25px, 비교선 291, hook 258, 알약 위칸 147 |

## 4. 렌더 확인 (3번, 모두 RENDER.lock 잡고 18분 안)

- 1차(03:33~03:53, 19구간x6장 + 넘침 11구간): 정상 구간 16개 ok, 넘침 구간 7개가 의도한 문구로 멈춤. 고친 것:
  1. burst_zoom: 카메라 1.35배 확대 뒤 넓은 쪽이 바뀌어 말풍선이 **중간에 오른쪽→왼쪽으로 뛰었다** → `burstSide`(떠 있는 동안 쪽 고정) 추가, 2차에서 끝까지 오른쪽 확인.
  2. combo_punch_money: 암전이 **성과 고지·질문 바까지 어둡게** 덮음 → ORDER 에서 punch·yearroll·pricetag 를 qbar·disclaimer 앞(아래 층)으로. 3차에서 확인.
  3. punch 연기가 밝은 회색 띠로 보임 → 한 단계 어둡게(그러데이션 .45→.32, 덩이 ×.85).
  4. define·define_long: 4초 구간이라 읽을 시간 검사(4.1·5.0초 필요)가 실제로 멈춤 → 시험 구간을 6초로(검사는 그대로).
  5. burst_body 는 시험 props 가 side 를 억지로 right 로 줘서 얼굴 덮음으로 멈춤(검사는 맞게 동작) → side 빼고 2차 ok.
  6. of_define_time 은 1차에 "ok": **효과는 t0~t1(±0.05초) 사이 프레임에서만 그려지고 검사도 그때만 돈다**. 2.2초 장면은 1.5초에 끝난 효과를 안 그려 검사도 안 했다 → 0.8초로 다시 찍어 멈춤 확인.
- 2차(03:55~04:11, 944초): growth 정지 화면에서 **알약이 끝점 금액 글을 덮고**(위칸 부족), 패널(760)이 가운데 인물 얼굴 왼쪽 끝(x≈850)에 닿음, "100만 원" 글을 곡선이 지나감 → 폭 700, 알약 줄만큼 위칸(+77px), 점 글을 오르면 왼쪽 위·내리면 오른쪽 위로(`labelSide`). define_long 은 정의 화면이 2.5초부터의 말 자막을 가림 → 정의 중 자막이면 멈추는 검사 추가.
- 3차(04:11~04:16, 306초): growth(알약·금액 글 겹침 없음, 패널 오른쪽 끝 790)·growth_cmp_body·define_long·combo_punch_money(고지 밝게 보임)·punch_qbar(질문 바 밝게 보임) ok, of_define_subs 가 "정의 화면이 말 자막 … 을 가립니다" 로 멈춤.
- 겹침: combo_burst_name(이름표 왼쪽 아래 + 말풍선 오른쪽 + 질문 바) 겹침 없음. combo_year_title 은 연도 dim 이 장 제목까지 흐림(의도: 회상 화면). **tag_disc_ctrl: 금액 효과(numswap 왼쪽 "300만 원")가 가격표(가운데 860)에 가려진다** → 가격표와 옆 패널·금액 효과를 같은 시간에 두지 않는다(편집 규칙; 자동 막기는 plan_effects 의 패널 배타 목록에 pricetag 추가 필요 — 내 파일이 아니라 못 함). tag_disc_none: pricetag 만으로는 성과 고지 안 뜸, tag_disc_ctrl: 금액 효과가 있으면 고지가 가격표 위에 보임.
- 레퍼런스 나란히: `D:/video-lab-work/night1229/fx2/work/compare_ref.jpg`(왼쪽 레퍼런스 칸, 오른쪽 우리 같은 순간 7쌍). 잰 크기 비교(우리 렌더, 픽셀 마스크):

| 효과 | 레퍼런스 | 우리 렌더 | 차이 |
|---|---|---|---|
| burst 2줄 (가시 포함 외곽) | ≈500x320 | 570x392 (burst_seq 24프레임, 배경과 차이 > 48 픽셀 상자) | +14%·+22% (우리 글 60px 가 레퍼런스 ≈50px 보다 큼) |
| punch 글자 높이 | ≈100 | 88 (붉은 픽셀 세로) | −12% |
| pricetag 민트 면 | ≈850x573 | 886x611 (테두리 13px 포함) | +4%·+7% |
| yearroll 숫자 높이 | ≈80 | 96 | +20% (인터뷰 위 dim 이라 크게 둠) |

### 4.1 움직임 곡선: 코드가 정한 곡선 vs 렌더된 프레임 (프레임별 오차)

방법(`D:/video-lab-work/night1229/fx2/measure.py`): burst 는 같은 장면을 효과 있이(burst_seq)·없이(burst_base) 9~24프레임 렌더해 차이 > 48 픽셀 면적 A 를 재고 배율 = √(A / 멈춘 뒤 평균 면적). pricetag 는 3~63프레임(2칸 간격 31장)에서 민트(#7FD3AE ±40) 픽셀의 위 끝 y(떨어짐)와 무게중심(흔들림 각 = −atan2(cx−960, cy−축 y)). 모델 값은 remotion `spring()` 을 node 로 직접 돌린 표(`spring_ref.json`).

| 움직임 | 프레임 수 | RMSE | 최대 오차 | CSV |
|---|---|---|---|---|
| burst 팝 배율 (0.3+0.7·spring 16/400/0.6) | 16 | 0.0054배 | 0.0207배 (11프레임, 가장 빨리 커지는 순간) | `fx2/curve_burst.csv` |
| pricetag 떨어짐 (태그 위 끝이 화면 안일 때) | 18 | 2.05px | 7.9px (9프레임, 위 끝이 화면 위에 잘림) | `fx2/curve_tag.csv` |
| pricetag 흔들림 각 | 25 | 0.772° → 고정 치우침 0.772° 빼면 **0.006°** | 0.018° | 같은 CSV |

- 흔들림 치우침 0.77° 는 움직임 오차가 아니라 재는 방법의 한계: 멈춘 태그의 민트 무게중심이 960 에서 7px 왼쪽(띠·글자가 좌우 대칭 아님).
- 1차 측정에서 위 끝이 70 으로 나온 것은 로고 날개의 민트 비슷한 점 5개 때문 → 로고 칸(300x120)을 빼고 다시 쟀다.
- 진행률 곡선 맞추기(`fx2/fit.py` → `fit_burst.json`, p = (배율−0.3)/0.7, 16프레임): ease-out cubic 0.25초 RMSE 0.102 / cubic-bezier 격자 최선 (0.4,1.2,0.3,1.2)·8프레임 0.040 / spring 격자 최선 감쇠 18·강성 450·질량 0.7 0.0067 (코드 값 16·400·0.6 은 닫힌 식으로 0.0078). **넘쳤다 돌아오는 튕김은 cubic-bezier 로 안 맞는다**(한 번 넘는 곡선만 됨) → spring 으로 둔다.
- 이 오차는 "코드가 정한 곡선대로 그려지는가"의 확인이다. 레퍼런스의 실제 팝·떨어짐 속도는 5초 간격 칸만 있어 **재지 못했다**(원자료 없음).

### 4.2 언제 쓰나 (발화와의 시간차)
- burst: t0 = 그 문장 첫 음절 −0.1초(말보다 살짝 먼저 터져야 "터지는" 느낌, 0.10초에 다 커짐 → 첫 음절에 이미 읽힘). t1 = 문장 끝 +0.3초.
- punch: t0 = 질문 직전 컷 경계, tw = 첫 음절. 끝은 대답 시작 전 컷.
- pricetag: t0 = 혜택을 말하기 시작한 단어(예 "블프라서") −0.2초 → 0.27초에 자리, note.t = 기간을 말한 시각.
- yearroll: t0 = "그전에는"/연도 앞 말, tr(멈춤) = 연도를 말한 순간 ±0.1초(기본 tr 이 안 맞으면 tr 을 준다).
- 주기적 반복 금지: 같은 효과를 일정 간격으로 넣지 않는다. burst 는 한 편 2~4번, 감정이 실제로 튀는 문장에만.

## 5. 등록 방법 (메인 세션이 install_effects / wings-effects.patch 에 넣을 것 — 나는 안 고침)

새 파일 5개를 `editor/src/wings/` 에 복사: `Width.tsx Burst.tsx Tag.tsx Recall.tsx Growth.tsx` (lab/effects/wings/ 에 있음). Wings.tsx 변경은 `D:/video-lab-work/night1229/fx2/wings_fx2.diff`(47개 설치본 대비 52줄, CRLF 무시 diff):
1. import: `{Burst, Punch} from './Burst'`, `{PriceTag} from './Tag'`, `{Define, YearRoll} from './Recall'`, `{Growth} from './Growth'`.
2. derive: `burst·punch·pricetag·yearroll·define·growth` → `{...e, _style: p.style, _bars: bars, _subs: p.subs, _words: o.words}`.
3. 성과 고지 spans 에서 `e.type !== 'pricetag'` 제외(판매 가격은 성과가 아님).
4. EVENT: `burst: Burst, punch: Punch, pricetag: PriceTag, yearroll: YearRoll, define: Define, growth: Growth`.
5. ORDER: `'bars'` 뒤 `'growth'`, `'emoji'` 뒤 `'burst'`, `'ifthen'` 뒤 `'punch', 'yearroll', 'pricetag'` 를 **`'qbar', 'disclaimer'` 앞에**.
6. isTop 에 `|| e.type === 'define'`(자막·로고까지 덮는 맨 위 층).
- 확인: 시험 편집기에서 `tsc --noEmit --strict --jsx react-jsx --moduleResolution bundler` exit 0 (growth 넣은 뒤 다시 돌림).
- plan_effects 쪽 제안(내 파일 아님): growth 를 옆 패널 배타 목록(PANELS)에, pricetag·define 을 "가운데 전체" 배타로. docs/EFFECTS.md 에 2절 쓰는 곳/안 쓰는 곳.

## 6. 한계 · 확인 못 한 것

- 레퍼런스 움직임 시간은 재지 못함(5초 격자뿐). 스프링·흔들림·굴림 곡선 값은 정한 값이고 4.1절 오차는 코드 대 렌더 비교다. 표본은 효과마다 1편.
- yearroll·define·growth·punch 의 움직임은 정지 화면으로만 봤다(프레임별 곡선은 burst·pricetag 만).
- 효과 검사는 그 효과가 그려지는 프레임에서만 돈다(1차 of_define_time). 전 구간 렌더에서는 반드시 걸리지만, 몇 장만 찍는 미리보기는 못 잡을 수 있다.
- 겹침 자동 막기 없음: pricetag 는 가운데 860 폭이라 같은 시간 옆 패널·금액 효과를 가린다(tag_disc_ctrl). bg 'none' 을 인터뷰 위에 쓰면 얼굴을 가린다 → 'none' 은 B롤·화면 위에서만.
- burst 의 얼굴 원은 입 위치와 face 반지름으로 어림한 것(얼굴 검출 없음). 인물이 크게 움직이면 ax·ay 를 다시 잡아야 한다. 카메라 확대 3배처럼 얼굴이 화면을 채우면 멈춘다.
- 글 폭은 Black 표로 재서 800·700 굵기는 실제보다 1~3% 넓게 잡는다(넘침 쪽으로 안전).

## 7. 후속 (12-29 07:30~, fxreg 비교에서 다르게 나온 정지 화면 10장)

fxreg 가 등록본(i53)으로 다시 찍은 화면과 내가 남긴 `fx2/work/stills` 를 비교했더니 10장이 달랐다(`fxreg/cmp_fx2.log`). punch_hook 5장·growth·growth_cmp_body 는 수정 전에 찍은 화면이라 설명된다. 원인을 몰랐던 3장을 다시 찍어 확인했다(`fx2/run_rep.sh`, 잠금 07:38~07:42, CUDA_VISIBLE_DEVICES=-1; 결과 `fx2/rep_cmp.log`, 확대 비교 `fx2/rep/crops.png`).

| 화면 | 남긴 화면을 찍은 시각 | 원인 | 재현 |
|---|---|---|---|
| tag_disc_ctrl 5프레임 | 04:01 (2차) | 2차 렌더는 03:55:04 에 번들을 만들었다. ORDER 를 바꾼 Wings.tsx 는 03:55:44 에 저장됐다. 그래서 옛 순서(pricetag 가 고지 **위**)로 찍혀 떨어지는 태그의 그림자가 고지 왼쪽 끝(x 1435~1497, y 34~72)을 최대 11 만큼 어둡게 했다 | ORDER 만 옛것으로 돌려 찍은 화면 = 남긴 화면, **다른 픽셀 0** |
| punch_qbar 12프레임 | 03:44 (1차) | 1차에서만 0.4초를 찍었다. 3차에서는 0.4초를 빼고 찍어서 낡은 화면이 남았다. 그 뒤 바뀐 것은 둘이다. ① 연기를 어둡게 함(Burst.tsx): y 598~1079, 최대 31. ② ORDER 변경: 질문 바가 어둡게 덮였었음, y 1026~1079 | 옛 ORDER 로 찍은 화면과 남긴 화면의 차이는 연기 부분뿐 |
| combo_punch_money 12프레임 | 03:51 (1차) | punch_qbar 와 같다. ① 연기 변경, ② ORDER 변경: 성과 고지가 어둡게 덮였었음, x 1435~1879, y 34~72, 최대 90 | 옛 ORDER 로 찍은 화면과 남긴 화면의 차이는 연기 부분뿐 |

- **렌더 비결정성 아님**: 지금 판으로 6장(3구간 x 5·12프레임)을 3번 찍었고, 1·2·3회와 마지막 1회가 모두 다른 픽셀 0 이다. 글꼴 로딩 차이도 없었다(글자 부분 차이 0).
- 지금 판이 의도대로인지 눈으로 확인했다. 고지와 질문 바는 암전·가격표 위에 밝게 보이고, 가격표 그림자는 고지 밑으로 들어간다. `work/stills` 의 해당 장은 지금 판으로 바꿔 두었다.
- 교훈(편집 규칙): 렌더 도중에 효과 파일을 고치면, 이미 번들을 만든 렌더에는 고친 것이 안 들어간다. 다시 찍을 때는 앞서 찍은 **모든 시각**을 같이 찍는다(3차에서 0.4초를 빠뜨려 낡은 화면이 남았다).
- lab 파일은 고칠 것이 없었다(효과 코드 문제가 아니라 내 시험 순서 문제).
