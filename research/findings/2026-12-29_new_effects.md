> 이 문서는: 2026-12-29 kb TOP 8(2026-12-29_technique_backlog.md 1절) 가운데 새로 만든 효과 6개와 기존 효과 옵션 2개의 사용법·props·타이밍·넘침 처리·시험 결과·등록 방법이다 (fx, 2026-12-29).

## 0. 요약

| 순위 | ID | 효과 (type) | 파일 | 시험 | 렌더 정지 화면 |
|---|---|---|---|---|---|
| 1 | DT-144 | 단축키 키캡 + 화살표 + 동작 라벨 (`keys`) | `effects/wings/Keys.tsx` | `tests/test_keys.mjs` | keys, keys_zoom, keys_corner, of_keys |
| 2 | DT-143 | 일시정지 복사 프롬프트 카드 (`promptcard`) | `effects/wings/Note.tsx` | `tests/test_note.mjs` | prompt, prompt_long, prompt_body, of_prompt, of_prompt_key |
| 3 | DT-141 | 팁·주의 카드 (`tip`) | `Note.tsx` | `test_note.mjs` | tip_left, tip_right_body, tip_bottom_hook, of_tip |
| 4 | DT-161 | 조건 → 결과 점선 한 줄 (`ifthen`) | `Note.tsx` | `test_note.mjs` | ifthen(질문 바 있음), ifthen_long_hook, of_ifthen |
| 5 | DT-135 | 문서 색 구획 (`marker` 의 `color`·`label` 옵션) | Wings.tsx 수정 (diff) | 정지 화면만 | bands |
| 6 | DT-154 | 진입장벽 막대 (`bars`) | `effects/wings/Bars.tsx` | `tests/test_bars.mjs` | bars, bars_body_right, of_bars, of_bars_body |
| 7 | DT-03 변형 | 감정 대사만 크게 (자막 `big`) | Wings.tsx 수정 (diff) | 정지 화면만 | big_intro, big_body, big_long, of_big |
| 8 | DT-134 | 빈칸 문장 → 정답 리빌 (`blank`) | `Note.tsx` | `test_note.mjs` | blank, blank_long, blank_hook, of_blank |

- 정지 화면: `D:/video-lab-work/night1229/fx/work/stills/<구간>/<구간>_<프레임>.png` (구간마다 0.25·0.7·1.4·2.2·3.3초 5장), 3x2 시트 `D:/video-lab-work/night1229/fx/work/sheet_<구간>.jpg`.
- 시험 편집기: `D:/video-lab-work/night1229/fx/ed` (score_ed 복사본, node_modules 는 `fx/node_modules` 교차점 → night1216/motion-camera/node_modules). props 만들기 `fx/make_props.py`, 렌더 `fx/ed/stills.mjs`(번들 한 번, 구간마다 오류를 잡아 `work/stills/log_*.tsv` 에 적음), 시트 `fx/sheet.py`.
- 만들지 않은 것(kb 지시): 시도 장부(→ `table`), 알약 칩(→ `chips`). 가시 말풍선(DT-147)·인물 뒤 대형 글자(DT-162, 누끼 필요)는 차점이라 이번에 안 했다. 강의 시작 시청 안내 배너는 기존 `badge` `cta` 로 된다(문구만 "전 구간 자막 · 1.5배속 추천"). 단, 레퍼런스(ktvRbNcAtwc 5초)는 화면 아래 자막 위, 우리 badge 는 위쪽 띠다.

## 1. 근거와 측정 (확인한 것 / 추정)

원본 영상은 이 PC 에 없다(refs 에는 info.json 만). 측정은 `lab-work/<ID>/grid.jpg`(1280x720 원본을 320x180 칸으로 줄인 5초 간격 격자)의 칸을 1920x1080 로 6배 늘려 잰 값이라 **±12px 안팎 오차**가 있다. 움직임(팝·솟음·지우개)은 모두 Gemini 설명뿐이라 타이밍은 레퍼런스에서 재지 못했다 → 우리 기존 효과의 등장 0.2~0.35초·퇴장 0.25초 관례를 따랐다(추정). 표본은 효과마다 1편(tip 만 2편).

| 효과 | 본 칸 (잘라 늘린 그림 `D:/video-lab-work/night1229/fx/ref/`) | 잰 값 (1920 기준) | 우리 값 |
|---|---|---|---|
| keys | vCqthPhu3Uc 75초 (`vCqt_key75.png`) | 키캡 ≈220x120, 글자 ≈80px, 아래 화살표 ≈290px(주황 갈색), 라벨 상자 ≈540x125·글자 ≈60px(자주색) | "Ctrl" 키캡 220x112·64px, 화살표 150px, 라벨 높이 104·54px, 자주 #8E1F5C |
| promptcard | bqNiyRe1gaY 100초 (`bqNi_prompt100.png`) | 카드 ≈1170x770(왼쪽 2/3), 제목 ≈70px, 본문 ≈30px 11줄, 뒤 화자 흐림, 아래 남색 알약 | 카드 폭 1400, 본문 44→28px, 뒤 blur 10px·밝기 .62, 아래 주황 알약 "일시정지해서 복사하세요" |
| tip (메모) | M0sOvOebZHA 50·75초 (`M0sO_tip50.png`, `M0sO_tip75.png`) | 스프링 메모장 ≈530x500, 제목 + 노란 밑줄, 본문 ≈44px 4~5줄 | 폭 600, 제목 46px + 노란(주의는 빨강) 밑줄이 0.4초에 그어짐, 본문 40→28px |
| tip (캡슐) | J7D04PW0xmk 80초 (`J7D0_tip80.png`) | 흰 캡슐 ≈1460x90, 전구 아이콘, 한 줄 ≈36px, 화면 맨 아래 | 흰 캡슐 한 줄 40→28px, 앞에 TIP/주의 딱지, 자막 바로 위(아래 176/hook 250/body 190) |
| ifthen | uK42llzHjmY 75초 (`uK42_ifthen75.png`) | 왼쪽 글 x≈145, 오른쪽 글 끝 x≈1705, 글자 ≈72px, 점선 ≈520px, 기준선 y≈855 | 폭 1640 가운데, 64→36px, 점선 최소 160px, 결과 글만 노랑. 자리는 자막 위(우리 자막이 그 높이에 있음) |
| blank | yR8_v58kN2c 60·75초 (`yR8__blank60.png`, `yR8__blank75.png`) | 슬라이드 안 "모두 ○○ ○○ 으로" — 빈칸은 글자 수만큼 ○, 정답 "세로 방향" 빨강, 글자 ≈78px | 종이 카드, 72→40px 두 줄, ○ 는 0.72배(1차 정지 화면에서 넘침), 정답 빨강 #E5322D + 손그림 타원 |
| bars | ZnOIxdtojSQ 110초 (`ZnOI_bar110.png`) | 회색 막대 ≈300x470·300x420, 간격 ≈160, 기준선 y≈900, 막대 위 작은 회색 메모 | 어두운 패널 680 폭 안 2~4개, 막대 폭 = 칸의 62%(최대 220), 강조 초록 + 방사선 7개 |
| marker 색 | Yqo0zcaqi7Q 110초 (`Yqo0_band110.png`) | 주황·초록·파랑 반투명 가로 띠가 단락 전체를 덮음, 위쪽에 탭 모양 | 이름 색 5개(곱하기), 직사각 전체, 이름 딱지는 구획 오른쪽 위 안쪽 |
| 자막 big | pVZxBVM4do8 45·50·70초 (`pVZx_big45/50/70.png`) | 글자 높이 ≈105px → 약 112~116px 글꼴, 글자 아래 끝 y≈1000, 가운데, 흰 글씨 검은 테두리 | 112px(한 줄 1760 에 맞춰 72px 까지), body 는 92px·폭 1180 |

- kb 표의 DT-03 "화면 중간 높이" 는 이 영상 썸네일 3칸과 다르다: 세 칸 모두 아래 자막 자리에서 크기만 커졌다. 그래서 자리는 그대로 두었다.
- 레퍼런스 ZnOIxdtojSQ 의 막대는 숫자 눈금이 없다(높이만 비교). 우리 `bars` 도 숫자를 그리지 않고, `h` 는 "말한 크기 차이"를 보이는 상대 높이라고 적었다.

## 2. 효과별 쓰는 곳·props·타이밍·넘침

공통: 시각은 섹션 타임라인 초. 글은 **실제로 말한 말을 잘라 쓴 것**(조사·어미만 뗌). 넘치면 글자를 줄이고, 최소 크기로도 안 되면 **렌더를 멈추고 무엇을 고칠지** 알린다(조용히 잘리지 않음). 글 폭은 `fit.ts em()`(Pretendard Black 넉넉한 어림)으로 재고, 여러 줄 카드는 잰 줄을 그대로 한 줄씩 그린다(잰 줄 수 = 그린 줄 수). 실제 렌더에서 줄 끝은 칸보다 5~10% 안쪽에서 끝났다(prompt_long 정지 화면: 칸 1312px 에 줄 끝 최대 ≈1165px).

### 2.1 keys — 단축키 키캡 (Keys.tsx)
- 쓰는 곳: 화면 녹화 실습에서 키 조합·끄는 방향을 말할 때. 같은 조작이 반복되면 같은 틀로 다시.
- 안 쓰는 곳: 인물만 나오는 구간, 같은 자리 callout·typed, 한 화면 2개 이상.
- props: `{"type":"keys","t0":75.2,"t1":79,"keys":["Ctrl"],"dir":"down","label":"자동채우기","x":1180,"y":420}`
  - `keys` 1~4개(각 8자 이하), `dir` up/down/left/right(선택), `label`(선택, 12자 안팎), `tp` 누르는 시각(기본 t0+0.35).
  - `x,y` = 원본 녹화 px(묶음 왼쪽 위). 카메라 확대·이동을 **자리만** 따라간다(크기는 그대로 — keys_zoom 에서 확인). 없으면 위쪽 모서리(`side` right 기본, top 170).
- 타이밍: 키마다 0.08초 간격 스프링 팝(감쇠 12·강성 260) → `tp` 에 0.16초 한 번 눌림(6px 내려감) → 화살표 0.3초 그려짐 → 라벨 0.25초 밀려 들어옴 → 퇴장 0.25초 페이드. 1초 미만이면 멈춤.
- 넘침: 앵커 오른쪽 화면 끝(1880)까지, 모서리면 1100px 안에 묶음 전체를 배율로 줄인다. 0.6배 밑이면 멈춤(of_keys: x 1500 에 3키+긴 라벨 → "380px 안에 안 들어갑니다").
- 녹화 글자 피하기는 하지 않는다(callout 의 textRects 미사용). 자리는 편집자가 빈 곳으로 잡는다. — 한계.

### 2.2 promptcard — 일시정지 복사 프롬프트 카드 (Note.tsx)
- 쓰는 곳: 시청자가 따라 칠 **긴** 프롬프트를 말할 때 3~5초. 25자 안쪽이면 `typed`.
- props: `{"type":"promptcard","t0":12,"t1":16.5,"title":"숏폼 대본 3개 만들기","text":"너는 10년 차 …\n조건: …"}` (선택 `badge`, 기본 "일시정지해서 복사하세요")
- 자리: hook·intro 가운데 폭 1400(left 260), body 는 left 90(얼굴 원 x1560 앞에서 끝, 1490). 위 150, 아래 끝 = hook 690 / 그 밖 840.
- 타이밍: 카드 0.3초 떠오름(30px), 알약은 t0+0.35 에 0.3초 커짐, 퇴장 0.25초. 뒤 인물은 흐림+어둡게.
- 넘침: 44px 부터 1px 씩 줄여 들어가는 첫 크기. 28px 로도 넘치면 멈춤("두 카드로 나누세요", of_prompt: 20줄). intro 에서 28px 7줄로 들어가는 글이 hook 에는 안 들어간다(시험). `\n` 줄바꿈·빈 줄 유지, 폭보다 긴 어절(URL 등)은 글자 단위로 자른다.
- 안전: `sk-…`·`AIza…`·`ghp_…`·`xox…`·32자 넘는 영숫자 덩어리가 있으면 멈춤(of_prompt_key). 2초 미만도 멈춤.

### 2.3 tip — 팁·주의 카드 (Note.tsx)
- 쓰는 곳: 본 흐름 밖 보충(윈도우/맥 차이, 유료 플랜에서만, 자주 틀리는 곳). 3~5초.
- props: 메모 `{"type":"tip","t0":50,"t1":54,"text":"Mac 사용자는 Ctrl 대신 Command 키를 누르세요"}` / 주의 `{"type":"tip","t0":70,"t1":74,"kind":"warn","pos":"right","text":"무료 계정에서는 이 메뉴가 안 보입니다"}` / 캡슐 `{"type":"tip","t0":80,"t1":84,"pos":"bottom","text":"…"}` (선택 `title`, 기본 TIP/주의)
- 자리: left/right 메모(위 190, 폭 600, 화면 가장자리 80), 아래 끝 = hook 690 / body 오른쪽 680(얼굴 원 위) / 그 밖 840. bottom 캡슐은 자막 바로 위 한 줄(아래 176·hook 250·body 190, 질문 바만큼 같이 올라감).
- 타이밍: 메모는 스프링 팝(0.85→1배, 기울기 ±1°), 제목 밑줄 t0+0.25 에 0.4초. 캡슐은 0.3초 18px 떠오름. 퇴장 0.25초.
- 넘침: 메모 40→28px 여러 줄(칸 높이까지), 캡슐 40→28px 한 줄. 못 넣으면 멈춤(of_tip).
- 겹침: 캡슐·ifthen·typed·aside·누적 타이포는 같은 자리 → 같은 시간에 하나만. 메모는 옆 패널류(checklist·countlist·bars 등)와 같은 시간 금지.

### 2.4 ifthen — 조건 → 결과 한 줄 (Note.tsx)
- 쓰는 곳: 강의에서 자동화 구조 "~하면 → ~한다"를 사례마다 한 줄씩. 인물 샷 유지.
- props: `{"type":"ifthen","t0":75,"t1":80,"a":{"text":"새 댓글이 달리면","t":75.2},"b":{"text":"AI가 답 초안을 쓴다","t":76.6}}` (선택 `bottom`)
- 타이밍: `a.t` 에 조건 글 0.3초(왼쪽에서 30px) → `a.t+0.2` 부터 `b.t` 까지 점선이 늘어남(최소 0.3초) → `b.t` 에 결과 글(노랑)과 끝 점. t0 ≤ a.t < b.t < t1 아니면 멈춤.
- 넘침: 두 글+점선 160px+간격이 1640 안에 64→36px. 36px 밑이면 멈춤(of_ifthen). 긴 예(ifthen_long_hook)는 42px.
- 자리: 자막 위 한 줄(아래 176·hook 250·body 190), 질문 바만큼 올라감(ifthen 정지 화면에서 확인). hook 의 두 줄 큰 자막(윗선 y≈700)과는 겹친다 → hook 에서는 자막을 한 줄로.

### 2.5 blank — 빈칸 → 정답 리빌 (Note.tsx)
- 쓰는 곳: 강의·인터뷰 결론을 말하기 직전. 정답 = 실제로 말한 말 그대로, `tr` = 정답 단어 시작 시각(words.json).
- props: `{"type":"blank","t0":60,"t1":66,"pre":"AI 부업 수익은 결국","answer":"사는 사람","post":"에서 갈립니다","tr":63.1}` (선택 `title`, `bottom`, `top`)
- 자리: 기본은 **자막 위**(아래 190·body 200·hook 390, 질문 바만큼 올라감). 1차 렌더에서 위(top 170)에 두었더니 인물 눈을 덮었다 → 바꿈. hook 기본 자리는 인물 턱을 덮었다(blank_hook) → hook 에서는 얼굴을 보고 `top`/`bottom` 을 준다. 화면 녹화 위에서 위로 두려면 `top`.
- 타이밍: 카드 0.3초 → 빈칸(정답 글자 수만큼 ○, 점선 밑줄) 유지 → `tr` 에 정답이 0.35초에 왼쪽부터 드러남(지우개처럼, ○ 는 같이 사라짐) → `tr+0.3` 에 빨간 손그림 타원 0.4초. `tr` 은 t0+0.5 이상, t1−0.8 이하(아니면 멈춤).
- 넘침: 문장 전체가 두 줄 안 72→40px(`fitText` 2줄). 40px 밑이면 멈춤(of_blank). 빈칸 폭 = 정답 글 폭(투명 글로 자리 잡음) → 드러날 때 문장이 밀리지 않는다.

### 2.6 bars — 진입장벽 막대 (Bars.tsx)
- 쓰는 곳: "다른 건 문턱이 높은데 이건 낮다"를 말로 비교할 때. 대상 이름·메모는 말한 것만.
- 안 쓰는 곳: 실제 수치를 말했을 때(→ table·scorebar·numswap), 말하지 않은 비교 대상, 같은 시각 다른 옆 패널.
- props: `{"type":"bars","t0":105,"t1":112,"title":"시작 문턱","items":[{"label":"유튜브","h":0.9,"t":105.2},{"label":"애드센스","h":0.8,"t":106.4,"note":"승인 6개월~1년"},{"label":"애드포스트","h":0.25,"t":109.8,"hi":true}]}` (선택 `side` left/right, `top`, `w`, `x`)
- 자리: 얼굴 반대쪽 x 90, 위 170, 폭 680(1차 760 은 인물 얼굴 왼쪽 끝에 닿아 줄임), 아래 끝 = hook 690 / body 오른쪽 680 / 840.
- 타이밍: 각 `t` 에 막대 0.5초 솟음 + 이름 0.3초, 메모 t+0.35, 강조 막대 방사선 t+0.45 에 0.35초. 퇴장 0.25초.
- 넘침: 이름은 칸 폭에 40→26px, 메모 28→20px, 막대 영역 220px 밑이면 멈춤(of_bars, of_bars_body: body 오른쪽 4개 긴 이름).

### 2.7 marker `color`·`label` — 문서 색 구획 (Wings.tsx)
- 쓰는 곳: 프롬프트·결과 문서를 "역할 / 조건 / 출력 형식"처럼 덩어리로 설명할 때. 말하는 순서대로 marker 를 하나씩(`t0` = 그 구획을 말하기 시작한 시각).
- props: `{"type":"marker","t0":3.2,"t1":9,"x":320,"y":205,"w":1250,"h":190,"d":0.5,"color":"orange","label":"역할"}` — `color` 는 orange·green·blue·pink·yellow 또는 CSS 색. `color` 가 있으면 형광펜(아래 88%)이 아니라 **직사각 전체**를 칠한다. `label` 은 구획 오른쪽 위 안쪽 딱지(칠이 60% 지나면 0.2초에 뜸).
- 1차 렌더: 딱지를 구획 위 바깥에 두었더니 줄 간격(≈95px)이 좁아 위 구획을 덮었다 → 오른쪽 위 안쪽으로 옮김. 오른쪽 끝까지 글이 찬 문서면 딱지가 글을 덮는다 — 그때는 `label` 을 빼거나 w 를 넓힌다.
- color 없는 기존 marker 는 그대로(green 형광펜, 같은 좌표).

### 2.8 자막 `big` — 감정 대사만 크게 (Wings.tsx Subs)
- 쓰는 곳: 놀람·반박·결심이 터진 한 줄. 한 편에 3~4번(검사는 안 함 — 문서 규칙).
- props: subs 한 줄에 `"big":true` → `{"t0":70.2,"t1":72.8,"text":"돈 때문이죠 공무원 그만둔 건","hi":["돈"],"big":true}`
- 모양: 자리·색은 그 구간 자막 그대로, 크기만 112px(한 줄 1760 에 맞춰 줄임, body 는 92px·폭 1180 — 얼굴 원 앞), 굵기 900, 테두리 8. 등장 4프레임 1.12→1배 팝. 72px 로도 한 줄이 안 되면 멈춤(of_big). 두 줄로 접지 않는다.

## 3. 시험 결과 (실제로 돌린 출력)

```
node tests/test_keys.mjs  → test_keys ok 220 1688 0.65   ("Ctrl" 폭 220px, 3키+화살표+긴 라벨 1688px → 0.65배)
node tests/test_note.mjs  → test_note ok 44 34 8 40 42 43 (보통 프롬프트 44px, 긴 프롬프트 34px 8줄, 메모 40px, 긴 ifthen 42px, 긴 blank 43px)
node tests/test_bars.mjs  → test_bars ok 40 27 418 31    (이름 40px, 메모 27px, 막대 영역 418px, 긴 이름 31px)
tsc --noEmit --strict (fx/ed 전체, 새 파일 3개 + 수정 Wings.tsx) → 오류 0
```
세 시험은 test_myth.mjs 방식(순수 함수 블록만 잘라 fit.ts 와 합쳐 실행)이라 WINGS_NODE_MODULES 가 필요 없다. Node 24 의 `stripTypeScriptTypes` 를 쓴다.

렌더(stills.mjs, Remotion 4.0.300 renderStill) 1차(01:30, 27구간): 정상 18구간 렌더, 넘침 시험 8구간(of_*) 모두 **렌더가 멈추고** 고칠 내용을 알렸다(`work/stills/log_*.tsv`). bars_body_right(body 오른쪽 4개·긴 이름)도 멈췄다 — 실제로 안 들어가는 예라 of_bars_body 로 이름을 바꾸고 들어가는 예를 새로 넣었다. 1차 정지 화면에서 고친 것: blank 자리(눈 덮음)·○ 넘침·타원이 첫 글자를 긋는 것처럼 보임, bars 폭 760→680, marker 딱지 위치·구획 높이, keys 화살표 시작 전 점·흰 화면에서 안 보이는 +, big body 폭. 2차 렌더 결과는 4절.

## 4. 2차 렌더 확인

2차(01:48, 9구간)·3차(01:57, blank 3구간 + 연속 프레임) 렌더 모두 정상, of_bars_body 는 의도대로 멈춤. 고친 뒤 눈으로 확인한 것:

| 구간 | 확인 (정지 화면) |
|---|---|
| keys / keys_corner / keys_zoom | 시작 전 점 사라짐(f8). + 가 흰 화면에서 보임. 확대(1→1.6배) 중 묶음이 같은 글자 옆을 따라감, 크기는 그대로. 모서리 3키+긴 라벨은 0.65배로 줄어 화면 안 |
| bands | 구획이 줄 위·아래까지 덮음(1차는 위 12% 비어 글자 윗부분이 밖). 딱지 오른쪽 위 안쪽. 줄이 오른쪽 끝까지 찬 곳에선 딱지가 "?" 를 덮음 → 한계로 적음 |
| blank (연속 프레임 `work/sheet_blank_seq.jpg`, 1.17~1.97초 0.1초 간격) | 1.17 빈칸(○ 4개 다 보임) → 1.27 "사는 시" 까지 드러나고 남은 ○ 반쯤 → 1.37 다 드러남 → 1.57 타원 시작 → 1.87 완성. 드러나는 동안 앞뒤 글이 밀리지 않음. 타원이 이웃 글자 끝("국"·"에")에 4~8px 닿음 |
| blank / blank_long / blank_hook | intro·body 는 자막 바로 위에서 얼굴을 안 덮음. **hook(아래 390)은 인물 턱을 덮음** → hook 에서는 얼굴 위치를 보고 `top`/`bottom` 을 준다 |
| bars / bars_body_right | 폭 680 이 얼굴 왼쪽 끝 앞에서 끝남. body 오른쪽은 얼굴 원 위(680)에서 끝남 |
| big_body | 92px 상자가 x 1496 에서 끝나 얼굴 원(1560~) 앞 |

렌더에서 잰 크기와 레퍼런스(썸네일 6배, ±12px):

| 항목 | 레퍼런스 | 우리 렌더 | 차이 |
|---|---|---|---|
| "Ctrl" 키캡 | ≈220x120 | 220x110 (+두께 8) | 폭 0, 높이 −10 |
| 동작 라벨 상자 높이 | ≈125 | 104 | −21 (일부러 작게: 라벨이 키보다 커 보이지 않게) |
| 세로 화살표 길이 | ≈290 | 146 | −144 (일부러 짧게: 묶음을 한 덩어리로) |
| 큰 자막 글자 높이 / 아래 끝 | ≈105 / y≈1000 | 100 / y 989 | −5 / −11 |
| 프롬프트 본문 글자 | ≈30px | 44px(긴 글 34px) | 일부러 크게: 폰 화면에서 멈춰 읽기 |
| ifthen 글자 | ≈72px | 64px(긴 글 42px) | −8: 자막과 겹치지 않는 한 줄 폭 |

## 5. 등록 방법 (메인 세션이 install_effects / wings-effects.patch 에 넣을 것)

새 파일 3개를 Wings.tsx 옆에 둔다: `Keys.tsx`, `Note.tsx`, `Bars.tsx` (fit.ts 는 이미 있음). 아래는 score_ed(32개판) Wings.tsx 기준 전체 diff: `D:/video-lab-work/night1229/fx/wings_new_effects.diff`. 지금 패치판은 Subs 에 노란 박스(`yb`)가 들어가 있어 body 줄은 손으로 합친다.

1. import
```ts
import {Keys} from './Keys';
import {Blank, IfThen, PromptCard, Tip} from './Note';
import {Bars} from './Bars';
```
2. EVENT 에 한 줄
```ts
  keys: Keys, promptcard: PromptCard, tip: Tip, ifthen: IfThen, blank: Blank, bars: Bars,
```
3. ORDER: `'ring'` 뒤 `'keys'`, `'checklist'`(패치판은 `'digits'`) 뒤 `'tip', 'bars'`, `'bigtype'` 뒤 `'blank'`, `'sumtype'` 뒤 `'ifthen'`, `'disclaimer'` 뒤 `'promptcard'` (질문 카드 바로 아래 — 흐린 배경이 다른 패널 위에 오게).
4. derive 의 evs 매핑에 한 줄 (redact 줄 앞)
```ts
    : e.type === 'promptcard' || e.type === 'tip' || e.type === 'ifthen' || e.type === 'bars' || e.type === 'blank' ? {...e, _style: p.style, _bars: bars}
```
5. `Sub` 타입에 `big?: boolean`, Subs 안 `lift` 줄 다음에 big 계산 3줄 + hook/intro/body 의 `fontSize`·`transform`·`whiteSpace` (diff 참고).
6. Sweep 에 `color` 인자(SWEEP 이름 색, color 있으면 직사각 전체), Marker 가 `color={e.color}` 와 `label` 딱지를 그림 (diff 참고).
7. EFFECTS.md 표에 2절의 "쓰는 곳·안 쓰는 곳·props" 를 한 줄씩.

## 6. 한계 · 확인 못 한 것

- 레퍼런스 원본이 없어 크기는 썸네일 6배 확대 측정(±12px), 움직임 타이밍은 하나도 재지 못했다(Gemini 설명뿐). 시청 효과는 검증 전이고, 조회수와의 관계는 상관일 뿐이다.
- 영상(움직임) 렌더는 하지 않았다. 정지 화면 5장/구간과 blank 리빌 연속 프레임만 봤다(4절).
- 함께 쓰는 조합(질문 바 + ifthen 만 확인), 컷 디졸브·화면 분할·B롤 위, outro 스타일, 진행자 노랑 자막 + big, 노란 박스 자막 + big 은 시험하지 않았다.
- keys 는 녹화 글자·다른 callout 을 피하지 않는다. tip·bars 는 다른 옆 패널과의 겹침을 검사하지 않는다(문서 규칙뿐).
- em() 어림이 넉넉해 실제 글은 칸보다 5~10% 짧다 → 넘침은 없지만 카드 오른쪽이 조금 빈다.
