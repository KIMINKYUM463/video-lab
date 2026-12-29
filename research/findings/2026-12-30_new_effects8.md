> 이 문서는: 2026-12-30 8차 효과(초안) — 기법 DB '분석 완료' 중 74개 효과로 안 되고 한국어 인터뷰·설명 롱폼에 쓸 3개 효과(wipe = DT-70, laugh = DT-02, preview = RC-15)를 만든 기록. 레퍼런스에서 잰 값·곡선 맞추기와 렌더 재현 오차(프레임별)·props·겹침 규칙·시험·정지 화면·회귀·등록 방법. 작업 폴더 D:/video-lab-work/night1229/fx8 (이하 fx8). lab 등록 전 초안.

## 0. 요약

| 순위 | DB ID | 효과 (type) | 파일 | 시험 (`node tests/…`) | 렌더 확인 (fx8/work) |
|---|---|---|---|---|---|
| 1 | DT-70 | 브랜드 색 곡면 와이프 (`wipe`) | `effects/wings/Wipe.tsx` + Wings(맨 위 층, derive 에서 t → t0·t1) | `test_wipe.mjs` | 연속 프레임 seq_wipe(클립 컷 2.0초)·seq_wipe_q(질문 카드 3.0초) / 멈춤 of_wipe_cut |
| 2 | DT-02 | 손글씨 'ㅋ·ㅎ' 흩뿌리기 (`laugh`) | `effects/wings/Laugh.tsx` | `test_laugh.mjs` | sheet_laugh(질문 바·얼굴 피하기)·sheet_laugh_hook·sheet_laugh_zoom(1.3배)·check2.jpg(고친 뒤) / 멈춤 of_laugh_face |
| 3 | RC-15 | 티저 '미리보기' 배지 + 본편까지 남은 초 (`preview`) | `effects/wings/Preview.tsx` | `test_preview.mjs` | sheet_preview(5→0)·sheet_preview_big(큰 글씨가 위)·check2.jpg(키운 뒤) / 멈춤 of_preview_intro |

- 기준 설치: `night1216/motion-camera/orig_v2/editor` 를 `fx8/i74/editor` 로 복사 + score_ed 의 index.ts·Root.tsx·Short.tsx·package.json + node_modules 교차점 → `python lab/scripts/install_effects.py fx8/i74` → "설치 완료: 화면 효과 74개". Wings.tsx(LF 로 맞춘) sha256 `f64c4f359d5d59f63ca09946831bbd261121323b083d06f0def2108a6782a388` = 7차 문서의 74개판 값(사본 `fx8/Wings.74.tsx`). lab·사용자 프로그램은 안 건드렸다(git 쓰기 없음, 설치기·기법 DB 안 고침).
- 고른 기준: ① status '분석 완료' + implementation.code 비어 있음(144개) ② 1~7차 문서(`*effects*.md`)에 한 번도 안 나온 ID(89개) 중 화면 효과(촬영·소재 그림·누끼·실물 소품 제외) ③ lab-work 에 grid·frame_diff·words 가 있음 ④ 한국 채널 레퍼런스 ⑤ 일이 작음(Inset `clash`, Cycle `SIDE_BUSY`, Wings `faceCuts` 그대로).
  - wipe(DT-70): 레퍼런스가 우리와 같은 장르(한국 AI 인터뷰, 9CiLGAzfjOM)이고 질문 카드 바로 앞에 쓴다 — AI윙스랩·AI롱폼연구소의 질문 카드 흐름에 그대로 맞는다. 기존 xfade(디졸브)는 채널 색이 없고, 질문이 바뀌었다는 표시가 약하다. 앞뒤 클립을 건드리지 않는 '덮어 그리기'라 코드가 작다.
  - laugh(DT-02): 'ㅋㅋ·ㅎㅎ'는 한국어에서만 되는 웃음 표시. 인터뷰 케미 장면(진행자·출연자 같이 웃음)에 지금은 쓸 효과가 없다(burst 는 놀람·반박, emoji 는 그림 하나). 글꼴 없이 SVG 획으로 그려 새 소재·라이선스가 필요 없다.
  - preview(RC-15): AI윙스 인터뷰는 hook(하이라이트 티저) 구간으로 시작한다. 한국 레퍼런스 7곳이 '[미리보기]' 배지를 쓴다. 배지만이면 logoSub 로 근사되지만, 0-FUhQKe-eU 의 "본편까지 남은 초" 원은 74개로 안 된다 — 그 부분이 새 것.
- 대조해서 뺀 것(이번에 처음 본 ID): DT-69(TV 노이즈 글리치 전환 — 2jy_r_UMA_w 50초 칸 한 장뿐이고 1~2프레임 고대비 잡음이라 번쩍임 위험, wipe 와 역할이 같음), DT-80(격자 증식 — 근거가 Gemini 설명만, verified_by '프레임 다시 안 봄'), DT-96(손글씨 질문 자막 — 손글씨 글꼴 라이선스 필요), DT-01·DT-99·DT-124·DT-66(밈·일러스트·누끼 소재 필요), DT-145·DT-23·DT-20·DT-106·RC-14·VJ-17(다른 영상 소재 여러 개 필요 — split·pip·frame 으로 근사), RC-02·07·08(chapter·subscribe 와 겹침), RC-03(namecard 여러 명 — 기존 효과 확장이라 이번 범위 밖), RC-05·DT-110(자막 코어 수정), RC-06(punch 로 근사), RC-04·RC-17(canvas·pip 에 글 한 줄 — 작지만 근거 영상이 lab-work 에 없음), VN-02(불씨 파티클 — 상시 장식, 말하는 사람 채널에 안 맞음), CT-001(컷 편집 규칙, 화면 효과 아님), 촬영 계열(DT-19·35~39·48~52·55·67·75·83·93·94·103·109·113·120·139·149·157~159, RC-20·22~25 등).

## 1. 근거와 측정 (확인한 것 / 추정)

자료: `lab-work/<영상>/grid.jpg`(5초 간격 320x180 칸 → `fx7/big.py` 6배 + 100px 눈금, **±12px**, 잘라 늘린 칸 `fx8/ref/*.jpg`), `frame_diff.csv`(160x90 회색 앞 프레임 차·area(20 넘게 바뀐 화소 비율)·밝기), `words.json`, 0-FUhQKe-eU `gemini_0.0-120.0.json`(남은 초 UI 의 말 설명 확인용). 원본 영상은 이 PC 에 없다. 비교 시트(레퍼런스 칸 | 우리 렌더): `fx8/compare_sheet.jpg`.

| 효과 | 레퍼런스(화면 확인) | 잰 값 | 우리 값 |
|---|---|---|---|
| wipe | 9CiLGAzfjOM 20·85초 칸: 화면 전체 진보라 위 연보라 원(중심 왼쪽 아래 구석), 85초 칸은 왼쪽 아래 구석에 어두운 작은 원(다음 장면 추정). 40초 뒤 Q 카드 | 색 진보라 (116,30,223)·연보라 (161,78,244)(칸 화소). 20초: 연보라 반지름 ≈1400(아래 끝 x 1400, 위 끝 x ≈900 → 중심 (0,1080) 원과 맞음). 85초: ≈1860 + 구석 원 ≈90. frame_diff 에 같은 꼴 변화 묶음 6번(19.79·22.79·37.54·40.57·84.75·87.79초, 각 ≈16프레임 0.53초) | 원 3개(A 진보라 → B 연보라 → C 다음 장면 구멍), 중심 (0,1080), 일정 속도 0.2초씩, A = t−0.25, B = t−0.117, C = t+0.05 (컷 앞뒤 3프레임 완전히 덮음), 끝 t+0.25. 색 `#741EDF`·`#A14EF4`(props 로 채널 색) |
| laugh | F5H7pwMD9Y4 70·100초 칸: 좌우 2분할 위 흰 손글씨 ㅋ·ㅎ 8개, **두 칸이 같은 자리·같은 글자**(틀) | ㅎ(90,290 높이≈170) ㅎ(430,160 ≈90) ㅋ(745,60 ≈100) ㅋ(55,720 ≈140) ㅎ(1085,95 ≈80) ㅋ(1755,100 ≈120) ㅎ(1805,415 ≈170) ㅋ(1860,990 ≈120), 획 ≈ 높이의 9~12% | 같은 8자리·크기, 획 11%, 기울기 ±3~8°, 그림자. 분할은 안 함(우리 소재는 대개 한 카메라). face 를 주면 얼굴에 걸리는 글자를 뺌 |
| preview | 0-FUhQKe-eU 왼쪽 아래 'Conversation starts in' + 흰 원 안 숫자(5~85초 칸 전부) / 한국 7곳 왼쪽 위 연두 테두리 '[미리보기]'(backlog_mining 36줄, 이번에 칸은 다시 안 봄) | 칸 숫자 84·79·74·69·64(5~25초)·4(85초) — 5초에 5, 80초에 80 줄어듦(실제 초). 45~80초 칸 숫자는 흐려 ±1 을 못 가림(43·38·33·28·23·18·13·8 로 읽혔으나 규칙값은 1 큼 — 읽기 오차로 봄, 확인 못 함). 0 이 되는 때 ≈ 89.16초 = frame_diff 큰 컷(면적 0.78, 이후 제목 카드). 85초 칸 4 = floor(4.16) → 버림. 원 호가 남은 만큼 짧아짐(칸에서 보임) | 왼쪽 위 (40,160) 연두 테두리 '미리보기' 40px + 선택 '본편까지' 30px + 지름 84 원(남은 비율만큼 흰 호, 숫자 34px, 버림) |

- 확인한 것: 위 자리·크기(칸 측정 ±12px), 색(칸 화소, JPEG 압축 오차 있음), frame_diff 시각·면적, 남은 초 숫자(칸 확대 `ref/rc15_ring.jpg`·`rc15_ring_zoom.jpg` — 5~25·85초 칸만 확실).
- 추정·못 본 것: DT-70 와이프가 나가는 방식(구석에서 다음 장면이 원으로 열림)은 85초 칸 한 장의 구석 어두운 원과 area 모형 맞추기로만 추정 — 원본이 없어 연속 프레임으로 못 봤다. 20·85초 칸의 반지름과 맞춘 모형은 조금 다르다(모형은 20초 시점 연보라 ≈880, 칸은 ≈1400 — 칸 시각이 정확히 몇 프레임인지 모름). DT-02 글자가 움직이는지(흔들림·그려짐)는 정지 칸이라 모른다. 한국 7곳 '[미리보기]' 배지의 크기·글자 크기는 이번에 안 쟀다(글 크기는 렌더를 보고 정함). 조회수와의 관계는 보지 않았다(상관일 뿐).

### 1.1 곡선 맞추기 — 레퍼런스 → 모델 → 렌더 (프레임별)

- wipe: `fx8/fit8_wipe.py` — 원 3개 모형으로 160x90 에서 '층이 바뀐 화소 비율'을 프레임마다 흉내 내 frame_diff area 와 맞춤(6번, 각 23점). 결과 `fit8_wipe.json`, 원자료 `curves/ref_wipe_area.csv`.
- laugh·preview: `fx8/fit8.py`(fx7 fit7 과 같은 cum/luma + step) → `fit8_out.json`, `curves/ref_*.csv`.
- 렌더는 CPU(swangle) 연속 프레임을 같은 잣대로 잼(`compare8.py` → `compare8_wipe_q.json`, `curves/wipe_cmp_wipe_q.csv`).

| 전환 | 레퍼런스 맞추기 (RMSE, 점 수) | 코드 모델 | 렌더 vs 레퍼런스 (프레임별 RMSE · 최대, 점 수) |
|---|---|---|---|
| wipe (DT-70, area) | **linear 0.056**(A 0.2초, B +0.133, C +0.3), cubic-out 0.059, sine-io 0.079, quad-io 0.086, cubic-io 0.103, cubic-in 0.116 (6번 평균, 23점씩). 한 번씩: 0.037·0.044·0.039·0.035·**0.084**(84.75초)·0.037 | linear 0.2초 원 3개(위) | 19.79초 **0.052 · 0.131**, 22.79초 0.056 · 0.119, 37.54초 0.055 · 0.133, 40.57초 **0.045 · 0.089**, 84.75초 0.079 · 0.173, 87.79초 0.055 · 0.118 (각 17점, ±1프레임 맞춤). 렌더 area 최고 0.29 ≈ 레퍼런스 최고 0.26~0.31 |
| laugh 두 번째 (DT-02 94.53초) | **step 0.019**, cubic-io 0.079 (12) | 한 프레임에 전부 | **0.027 · 0.034** (5, 렌더 프레임 28~32 — 30에서 한 번 0→0.996) |
| laugh 첫 번째 (68.70~69.40초) | **어떤 모델로도 잘 안 맞음**: 밝기 spring(12·200) 0.071, 누적 차 cubic-io(0.6초) 0.047·sine-io 0.048 (21) — 웃는 움직임·큰 자막과 못 가림 | (step 따름) | 안 잼. 원자료 `curves/ref_laugh_in1.csv`·`ref_laugh_in1_cum.csv` |
| preview 끝 (RC-15 89.16초 본편 컷) | **step 0.002**, cubic-io 0.109 (11) | t1(컷)에 한 프레임 | 렌더 안 잼(시험 구간 끝 = 구간 경계라 다음 프레임이 없음) |
| preview 숫자 | 읽히는 칸 6개가 1초 = 1씩 줄어듦(버림) | `floor(t1 − t)` | 시험: 0-FU 읽히는 칸 6점(5~25·85초)이 칸 숫자와 **6/6 같음**. 45~80초 8칸은 읽은 값이 규칙보다 1 작음(흐림 — 확인 못 함). 렌더 0.5~5.5초 숫자 5·4·3·2·1·0 눈으로 확인 |

- 결론: 와이프는 원 모형으로 RMSE 0.05 안팎(area 최고값의 약 20%)까지 맞고, 렌더도 레퍼런스와 같은 크기(0.045~0.079)로 맞는다. 84.75초 한 번만 크다(0.084/0.079 — 그 뒤 85.6~88초 내내 area 0.1~0.2 인 화면 움직임이 겹침). 웃음 글자는 step, 배지 끝도 step.
- 와이프는 1초 안 화면 전체 밝기가 바뀌지만 `tests/check_flash.py` 로 렌더 연속 프레임(seq_wipe.mp4·seq_wipe_q.mp4, 21프레임)을 보면 **"1프레임 튐 없음"**(둘 다).
- 주기적 줌·움직임 없음. 와이프는 질문이 바뀌는 컷에서만, 글자·배지는 움직이지 않는다(숫자만 1초마다 바뀜).

### 1.2 언제 (말과의 시간차, 레퍼런스 받아쓰기)
- wipe(DT-70): 6번 모두 질문·꼭지가 바뀌는 컷(40초 칸 뒤 Q 카드). 말과의 시간차는 이번에 words 를 안 맞춰 봤다(못 잼). 권장: t = 질문 카드 시작 또는 다음 꼭지 첫 컷.
- laugh(DT-02): 첫 번째 = "예전"(68.32) **+0.55초**(분할 컷 61.93초 뒤, "예전 같지가 않습니다" 웃으며 말함). 두 번째 94.53초 변화는 "너네?"(98.68)보다 4초 앞이라 짝을 못 정함(추정 안 함). 권장(가설): t0 = 웃음이 터진 첫 프레임(듣고 고름), 1~3초.
- preview(RC-15): 0초부터 본편 컷(89.16초)까지 내내. t1 = 본편 첫 컷.

## 2. 효과별 쓰는 곳·props·겹침 규칙

공통: 시각은 섹션 타임라인 초. 넘치거나 검사에 걸리면 렌더를 멈추고 무엇을 고칠지 알린다. 겹침 검사는 Inset.tsx `clash`(같은 시간 0.05초 넘게). **세 효과 모두 인물 영상을 다시 그리지 않는다**(MainLayer 안 씀) → 가림(redact)은 원래 층에 그대로 있어 `evs` 를 넘길 일이 없다.

### 2.1 wipe — 브랜드 색 곡면 와이프 (Wipe.tsx + Wings)
- 쓰는 곳: 인터뷰에서 질문(꼭지)이 바뀌는 컷, 질문 카드가 나오는 순간. 한 편 내내 같은 모양·같은 색.
- props: `{"type":"wipe","t":37.8}` (선택 `color`·`light` = #RRGGBB 채널 색)
- 그리기: Wings 맨 위 층(isTop, 자막·로고·장 카드와 같은 층 — 덮인 동안 자막·로고도 가림, 레퍼런스와 같음). derive 첫 줄에서 `t0 = t−0.25`, `t1 = t+0.25` 를 붙여 다른 효과의 겹침 검사·live 가 와이프를 본다.
- 검사: t 가 컷이 아님(`faceCuts` + 질문 카드 t0·t1, 1프레임 오차), 구간 처음·끝 0.25초 안, 색 꼴, 0.5초 안 다른 wipe·chapter·bumper·titlecard·flash.

### 2.2 laugh — 손글씨 'ㅋ·ㅎ' (Laugh.tsx)
- 쓰는 곳: 진행자·출연자가 같이 크게 웃는 1~3초. 한 편 1~3번. 받아쓰기에 웃음이 안 나오므로 편집하는 사람이 듣고 고른다(검사 없음).
- props: `{"type":"laugh","t0":68.9,"t1":70.5,"face":{"x":930,"y":240,"r":200}}` (face 는 원본 px, 카메라 t0·t1 둘 다로 바꿔 봄)
- 검사: 0.8~4초, body 금지, 같은 시간 SIDE_BUSY(옆 패널·화면 덮는 효과·burst·bigtype…) + msg·laugh·level·preview·title·brand·step·timecall·badge·slide·notify·frame·tier·income·teaser. 얼굴·성과 고지(오른쪽 위)·질문 바(아래)에 걸리는 글자는 빼고, 4개 미만이면 멈춤.
- 주의: face 를 안 주면 위 가운데 두 글자(745,60)·(1085,95)가 머리 위에 붙는다(laugh_hook 정지 화면). 정면 인물 컷이면 face 를 꼭 준다.

### 2.3 preview — '미리보기' 배지 + 남은 초 (Preview.tsx)
- 쓰는 곳: 맨 앞 하이라이트(hook 구간) 내내 한 번. 남은 초(`count`)는 티저가 40초 넘게 길 때(가설).
- props: `{"type":"preview","t0":0,"t1":42.5,"count":true}` (선택 `text` 6자 안)
- 검사: hook 아님, 3~90초, text 1~6자, t1 이 컷 아님, 같은 시간 level·title·badge·laugh·preview·pip(left). bigtype 같은 화면 덮는 효과는 막지 않는다(ORDER 상 배지 위에 그려짐 — preview_big 에서 확인).
- 마지막 1초 동안 숫자는 0 이다(레퍼런스 버림 규칙 그대로 — 85초 칸 4).

## 3. 시험 결과 (fx8/lab 에서 돌린 출력, `fx8/tests_out.txt`)

| 명령 | 출력 | 무엇을 보나 |
|---|---|---|
| `node tests/test_wipe.mjs` | `test_wipe ok 2203 0.2 -0.25 0.05` | 화면 대각 2203, 원 0.2초, 진한 원 t−0.25, 다음 장면 t+0.05. 출발 전 0, 컷 앞뒤 3프레임 완전히 덮음·구멍 닫힘, 연한 원 t+0.083 에 다 덮음, 끝 t+0.267, 일정 속도. 1프레임 오차 컷·질문 카드·0.5초 넘게 떨어진 wipe 통과 / t 없음·컷 아님·구간 처음·끝·색·겹친 wipe·chapter → 멈춤 |
| `node tests/test_laugh.mjs` | `test_laugh ok 8 6` | 글자 8개, 가운데 인물 자리(500~1420 × 250~830) 비움, 큰 얼굴이면 위 가운데 두 글자 뺌(6), 2.2배 카메라에서도 뺌, 오른쪽 위 얼굴, 성과 고지·질문 바와 닿는 글자 뺌, 획 경로 꼴 / 길이·body·얼굴 너무 큼·burst·msg·level → 멈춤, 질문 바·가림·nametag 통과 |
| `node tests/test_preview.mjs` | `test_preview ok 84 4 84` | 0-FU 읽히는 칸 숫자 6개 그대로(5초 84 … 25초 64, 85초 4), 원 비율 1·0.5, 1초마다 한 번에 줄어듦, 1프레임 오차 컷, bigtype·오른쪽 pip 통과 / intro·길이·text·컷 아님·level·왼쪽 pip·laugh → 멈춤 |

- **전체 `node tests/*.mjs` 33개 모두 exit 0**(새 3개 포함, test_count 는 `WINGS_NODE_MODULES=D:/video-lab-work/night1216/motion-camera/node_modules` 필요 — 기존 그대로). 줄별 출력 `fx8/tests_out.txt`.
- 시험 편집기 `tsc --noEmit --strict --jsx react-jsx --moduleResolution bundler --module esnext --target es2022 --skipLibCheck src/index.ts` **exit 0**(마지막 수정 뒤).
- 시험은 4~7차와 같은 방식(순수 함수 블록만 잘라 Width·Inset(·Cycle) 블록과 합쳐 node 로 실행).

## 4. 렌더 확인 (RENDER.lock, CUDA_VISIBLE_DEVICES=-1, Chrome gl=swangle = CPU, TEMP=night1229/tmp/fx8)

- `fx8/run_stills.sh`(빈 자리 400MB 미만이면 멈춤 → 잠금 → 연속 프레임 `seq_cpu.mjs` → 정지 화면 `stills_cpu.mjs`). 로그 render1(01:57~02:03)·render2(02:05~02:06)·render_reg(02:07~02:08). 잠금은 매번 스크립트가 풀었다. 소재는 `fx8/work/public` → fx7/work/public 교차점(읽기만). props 는 `fx8/make_props.py`.
- 1차 렌더 뒤 D: 빈 자리가 350MB 까지 줄었다 — Remotion 이 TEMP 에 남긴 assets 폴더(525MB)를 지우고 다시 994MB. 이후 렌더마다 TEMP·PNG 를 지웠다(시트·mp4 만 남김).
- 일부러 틀린 구간: of_wipe_cut("2.5초는 컷이 아닙니다…"), of_preview_intro("hook(맨 앞 티저) 구간에서만…") 은 1차에 멈춤. of_laugh_face 는 1차에 **안 멈춤**(얼굴 r 700 으로는 가장자리 글자 5개가 남아 규칙상 정상 — props 가 틀림) → r 900 으로 바꿔 2차에 "글자가 1개만 남습니다" 로 멈춤.
- 렌더를 보고 고친 것: ① 질문 바가 있을 때 오른쪽 아래 ㅋ(1860,990)이 바에 닿음 → 질문 바와 같은 시간이면 뺌(시험 추가). ② 글자 획이 얇아 보임(9%) → 11%. ③ preview 배지 글이 작음(32·24px·원 64) → 40·30px·원 84·숫자 34px.
- 눈으로 본 것(`work/seq_wipe.jpg`·`seq_wipe_q.jpg`·`sheet_*.jpg`·`check2.jpg`, 비교 `compare_sheet.jpg`):
  - wipe: 52프레임 구석에서 진보라 원 → 56 연보라 원 → 59~61 화면 전체 보라(컷 60 이 덮인 채 지나감, 로고·자막·질문 바도 덮임) → 62 구석에서 새 컷이 원으로 열림 → 67 끝. 질문 카드(3.0초)도 덮인 동안 나오고 원으로 드러남.
  - laugh: t0 한 프레임에 글자 6~8개, face 준 컷은 머리 위 두 글자가 빠짐, hook 큰 자막 위로도 겹치지 않음, 1.3배 확대 컷에서도 같은 자리(화면 기준).
  - preview: 0.5~5.5초 숫자 5·4·3·2·1·0, 원 호가 줄어듦, 로고 아래 겹침 없음. bigtype 이 배지 아래 가운데에 나와 겹치지 않음.
- 회귀: 7차 시험 props msg·notify × 6장을 이번 Wings(8차)로 다시 찍어 fx7 정지 화면과 화소 비교 → **12장 모두 0화소 다름**.

## 5. 등록 방법 (메인 세션이 install_effects / wings-effects.patch 에 넣을 것 — 나는 안 고침)

- 새 파일 3개를 `effects/wings/` 와 설치 대상 `editor/src/wings/` 에: `Wipe.tsx Laugh.tsx Preview.tsx` (staged 사본 = fx8/i74/editor/src/wings 와 바이트 같음, 줄바꿈 LF). sha256: Wipe `db62cbcf…`, Laugh `59f86790…`, Preview `87f455ca…`(렌더 뒤 주석만 고침). Wipe·Preview 는 Inset `clash`, Laugh 는 `clash`·Cycle `SIDE_BUSY`·Wings `camAt` 를 쓴다.
- 시험 3개 `tests/test_{wipe,laugh,preview}.mjs` → `lab/tests/`.
- Wings.tsx 변경 `fx8/wings_fx8.diff`(74개판 sha256 `f64c4f35…` 대비 5곳, +/− 13줄, 본문 CRLF — 74개판 사본에 `patch --binary -p1` 로 적용해 결과가 같은 것 확인): ① import 3줄 ② derive 첫 줄: wipe 의 `t` → `t0 = t−0.25`, `t1 = t+0.25` ③ derive: `laugh → {_style, _evs}`, `preview → {_style, _evs, _cuts: faceCuts(p)}`, `wipe → {_dur, _evs, _cuts: faceCuts + 질문 카드 t0·t1}` ④ EVENT 에 3개 ⑤ ORDER 에 `'preview'`(level 뒤)·`'laugh'`(msg 앞), isTop 에 `'wipe'`. 결과 Wings.tsx sha256(LF) `4e6f1c55aeb05c0ae2c9722bcea84cf24787471daf675946c363798963e46628`.
- install_effects.py: NEW 에 3개 파일, DONE 에 "wipe: Wipe"·"laugh: Laugh"·"preview: Preview", 메시지 74 → 77개·새 파일 35 → 38개, OLD 에 74개판 Wings 해시(`f64c4f359d5d59f63ca09946831bbd261121323b083d06f0def2108a6782a388`) 추가.
- plan_effects.py: 셋 다 자동 배치 대상 아님(wipe 는 질문 카드 앞 컷이라 자동으로 될 수 있으나 채널 색 결정이 먼저, laugh 는 듣고 고름, preview 는 hook 구간 끝 = t1 로 거의 자동 가능 — 다음 일).
- EFFECTS.md 표에 2절 세 줄(효과 수 74 → 77, 새 파일 목록, 시험 안내). 다른 효과 쪽 clash 목록에는 새 type 을 넣지 않았다(새 효과 쪽이 멈춘다 — 4~7차와 같은 방침). 단 wipe 는 derive 에서 t0·t1 을 얻으므로 "그 밖 전부"를 막는 효과(notify 등)는 같은 시간 wipe 에서 멈춘다(의도).
- 기법 DB: DT-70 → `effects/wings/Wipe.tsx (wipe)`, DT-02 → `effects/wings/Laugh.tsx (laugh, 분할 없이 글자만)`, RC-15 → `effects/wings/Preview.tsx (preview, count)`, doc = research/findings/2026-12-30_new_effects8.md.

## 6. 한계 · 확인 못 한 것 · 다른 파일에서 본 문제

- 레퍼런스는 기법마다 1편, grid 칸(±12px)·frame_diff(160x90)뿐. 와이프가 나가는 방식(구석에서 열림)은 칸 한 장 + 모형 맞추기로 추정. DT-02 첫 번째 나타남은 어떤 모델로도 잘 안 맞았다(원자료 `curves/ref_laugh_in1*.csv`). DT-02 의 2분할은 하지 않았다. 한국 '[미리보기]' 배지 크기는 안 쟀다.
- laugh 의 얼굴 피하기는 `face` 를 줄 때만 한다. 글자가 화면 속 글·손을 가리는지는 검사하지 않는다. 웃음이 실제로 터졌는지는 검사할 수 없다(규칙만).
- wipe 는 덮어 그리기라 컷이 덮인 3프레임 동안 지나가야 한다 — 컷 검사가 그것을 막는다. B롤(broll) 위에서는 B롤이 아래 층이라 와이프가 위에 그려진다(렌더 안 함). xfade 와 같은 컷이면 디졸브가 덮인 동안 지나간다(렌더 안 함).
- 실제 출연자 소재로는 안 했다(합성 시험 소재). 소리는 듣지 않았다. GPU(기본 gl) 렌더, outro·body, 전체 영상 렌더(움직임 이어 보기)는 하지 않았다. 시청 효과는 검증 전이다.
- **다른 파일 문제(고치지 않음, 보고만)**: Wings.tsx `Question`(질문 카드)의 흐림 배경이 `backdropFilter` 를 `opacity: p` 인 부모 안에 두어, Chrome 에서는 p 가 1 이 되는 t0+0.3초 한 프레임에 흐림·어둡게가 한 번에 켜진다(seq_wipe_q 99프레임: area 0.80 한 프레임 — 와이프와 무관하게 질문 카드마다 생길 것으로 추정. 다른 질문 카드 렌더로는 확인 안 함). check_flash 는 이 한 번 바뀜을 튐으로 잡지 않는다.
