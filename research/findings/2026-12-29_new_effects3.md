> 이 문서는: 2026-12-29 3차 효과 — 기법 백로그(DT-105·112·142·155·32)에서 53개 효과로 안 되는 것 5개(pip·quad·dict·scan·teaser)를 만든 기록이다. 레퍼런스 근거(잰 값)·props·겹침 규칙·시험·정지 화면·움직임 곡선 오차(레퍼런스와 프레임별)·등록 방법 (fx3).

## 0. 요약

| 순위 | ID | 효과 (type) | 파일 | 시험 (`node tests/…`) | 정지 화면 구간 |
|---|---|---|---|---|---|
| 1 | DT-112 | 출연자 위 오른쪽 위 결과물 재생창 (`pip`) | `effects/wings/Inset.tsx` | `test_inset.mjs` | pip, pip_vert(hook·세로), pip_left(로고 밑 태그), pip_qbar_disc, of_pip_face, of_pip_words |
| 2 | DT-142 | 결과물 4분할 + 가운데 얼굴 원 (`quad`) | `Inset.tsx` | `test_inset.mjs` | quad(세로 결과물 하나 포함), quad_hook(질문 바), of_quad_body, of_quad_clash |
| 3 | DT-32 | 말한 용어를 웹 사전 카드로 풀이 (`dict`) | `effects/wings/Lookup.tsx` | `test_lookup.mjs` | dict, dict_long(뜻 2개·질문 바), dict_body, dict_hook, of_dict_words, of_dict_tip |
| 4 | DT-105 | "끝까지 보면 드릴게요" 순서 점 + 잠긴 보상 카드 (`teaser`) | `effects/wings/Teaser.tsx` | `test_teaser.mjs` | teaser, teaser_open(열림), teaser_body, teaser_hook_qbar, of_teaser_words |
| 5 | DT-155 | 돋보기 검수 → 초록 승인 테두리 (`scan`) | `effects/wings/Scan.tsx` | `test_scan.mjs` | scan, scan_zoom(카메라 확대 중), scan_body, of_scan_offscreen, of_scan_words |
| 조합 | — | 같이 써도 되는 것 확인 | — | — | combo_pip_dict, combo_pip_name, combo_teaser_pip, combo_scan_marker |

- 순위 기준: 우리 채널(AI 부업 인터뷰·강의)에서 말하는 순간 바로 붙는가 > 기존 53개로 안 되는가 > 근거(화면 확인 + 프레임 측정)가 있는가.
- 만들지 않은 것: DT-163 프로그램 창 범퍼(상표 UI 모사 주의, titlecard 로 대부분 됨), DT-137 커튼·DT-140 3D 기울기 전환(전환은 Wings 본체 xfade 를 고쳐야 해 '새 tsx 만' 범위 밖), DT-138 QR 띠(폰 시청자는 못 찍음, 링크 글은 말한 말이 아님), DT-45 알림 목업(알림 글을 지어내야 함), DT-14 출연자 위 챕터 제목(`title` 로 됨), DT-162(누끼 필요). DT-95 '약 ○억 원' 알약은 2차 판단대로 bigtype+sub.
- 작업 폴더: `D:/video-lab-work/night1229/fx3/` — 시험 편집기 `ed/`(fxreg/ed53 = 53개 설치본 복사, node_modules 교차점), props `make_props.py` → `work/build/<구간>/props.json`, 시험 소재 `work/public/`(r1~r4.mp4·v1.mp4 = ffmpeg 합성 6초, doc.mp4 = qsheet.png 를 회색 바탕에 놓은 정지 문서 화면), 렌더 `run_final.sh`(잠금 → `ed/seq.mjs` 연속 프레임 → `ed/stills2.mjs` 정지 화면), 시트 `sheet.py` → `work/sheet_<구간>.jpg`, 레퍼런스 곡선 `fit_ref.py`·`lum.py`, 렌더 곡선 `measure.py`.

## 1. 근거와 측정 (확인한 것 / 추정)

원본 영상은 이 PC 에 없다. 쓴 자료: `lab-work/<ID>/grid.jpg`(5초 간격 320x180 칸 → 1920 으로 6배, **±12px**) 와 `lab-work/<ID>/frame_diff.csv`(vlab frames: 전 프레임 변화량·면적·평균 밝기). frame_diff 로 **등장 시간·곡선을 프레임 단위로 잴 수 있었다**(2차는 못 함). 표본은 효과마다 1~2편.

| 효과 | 레퍼런스(화면 확인) | 잰 값 (1920 기준 / frame_diff) | 우리 값 |
|---|---|---|---|
| pip | -YnlVYfoamI 5·10·15초: 정면 출연자, 오른쪽 위 창에 B롤 | 창 ≈683x374 at (1187,48). 창 안 컷 5.10·7.20·9.67·10.93·14.77초 면적 0.053~0.113(창 넓이 0.123 의 43~92%). **등장 131~160 프레임(4.37~5.33초), 퇴장 450~479(15.0~15.97초) 각 31프레임 평균 밝기가 167.2→151.5·158.1→166.5 로 연속 변화** (`fx3/curve_pip_ref.csv`) | 672x378 at (1198,96), 등장·퇴장 = 길이의 20%(최대 1초) |
| quad | bqNiyRe1gaY 0·5·10초 / yo73CZEj4LY 35·40초 | 바탕 (182,220,241). 칸 897x487 at (38,34)·(973,34)·(38,561)·(974,562), 사이 ≈39·41. 가운데 원 지름 ≈290 at (955,550). 지속 bqNi 0~19.17초, yo73 30.40~40.27초. 들어가고 나갈 때 **한 프레임 컷**(면적 0.76~0.78) | 바탕 #B6DCF1, 칸 619x348(intro)·534x300(hook), 사이 32, 원 지름 = 칸 높이 0.6(209). 컷 |
| dict | tT3XwwuPelM 115초 | 카드 ≈1017x349 at (440,673): 파란 머리 띠 + 닫기 X, 파란 큰 용어, '1. 뜻' 한 줄. **113.45초 한 프레임에 밝기 113.6→133.9(면적 0.17), 이어 4프레임 면적 0.20~0.22 변화 뒤 멈춤** | 폭 520~760, 머리 띠 56, 용어 64→44, 뜻 34→26. 컷으로 나타나 0.13초(4프레임) 자리 잡기 |
| teaser | V2FFYHEL36U 65·70초 / 1dvM89NMK3s 25초 | 진행선 위 점 3개 + 이름 → 선 끝 카드(파일 아이콘 + 주황 자물쇠 + 이름), 70초에 카드 아래 주황 칩. 자막 "끝까지 보시면 맨 마지막에 …프롬프트 전달 드릴게요". 1dvM: 22.92초 컷(면적 0.49) 뒤 23.00~23.50초 면적 0.07~0.10 → 0.02(카드 자리 잡기 ≈0.5초) | 띠 1760x210(자막 위), 카드 560x150, 제목 40→28, 점 글 28→20, 카드 스프링(감쇠 14·강성 160) |
| scan | ZnOIxdtojSQ 80·85초 (60fps 파일, 30fps 원본을 두 번씩) | 목업 카드 위 돋보기 + 회색 '검수중' 칩 → 초록 테두리·'✓ 승인' 칩. **78.80~83.60초 면적 0.008~0.011 변화가 이어짐 = 돋보기 이동 4.8초(마지막 0.15초 변화량 0.76→0.27 = 느려지며 멈춤), 83.63·83.68초 두 프레임 면적 0.020 = 승인 전환, 83.70~83.87초 변화량 0.62→0.27 = 0.2초 잦아듦** | 돋보기 반지름 80·배율 1.8, 양 끝 느리게(코사인), 승인 테두리 0.2초, 칩 팝 0.25초 |

- 확인한 것: 위 표의 크기·자리(칸 측정)와 frame_diff 시각·면적·밝기(전 프레임 측정값).
- 처음엔 ZnOI 86.42~86.80초(24프레임, 면적 0.04~0.10)를 승인 전환으로 읽었으나, 85초 칸에 이미 초록 테두리가 있어 틀렸다 → 83.63초로 고침(테두리 0.4→0.2초). 86.42초 변화는 다음 화면으로 넘어가는 것(추정).
- 추정: pip 밝기 곡선을 '투명도'로 읽은 것(창이 미끄러져 들어와도 평균 밝기는 비슷하게 변한다 — 페이드인지 슬라이드인지는 칸 사진으로 못 가림. 5초 칸에서 창 자리는 같다). dict 의 4프레임은 움직임 크기(몇 px)를 못 잼. scan 의 0.4초 전환에서 테두리와 칩 중 무엇이 먼저인지 모름. teaser 의 V2FF 등장 움직임은 frame_diff 에 문턱(3) 넘는 변화가 없어 못 잼(흰 화면 위 작은 그림).
- 근거 자료: 잘라 늘린 칸 `fx3/ref/`, 모음 `fx3/ref_sheet.jpg`·`ref_ynl.jpg`·`ref_locks.jpg`. 조회수와의 관계는 보지 않았다(상관일 뿐).

## 2. 효과별 쓰는 곳·props·겹침 규칙

공통: 시각은 섹션 타임라인 초. 넘치거나 검사에 걸리면 렌더를 멈추고 무엇을 고칠지 알린다. 화면 글은 **props.words(받아쓰기) 에서 t0-3~t1+3초 안에 말한 말**만(띄어쓰기·문장부호 무시, Width.tsx `saidNear`). derive 가 `_style _bars _words _evs(같은 섹션 효과 전부 + 자동 질문 바·고지) _clips(인물 클립)` 를 붙인다. 같은 자리 효과가 같은 시간(0.05초 넘게)에 있으면 멈춘다(`clash`, Inset.tsx).

### 2.1 pip — 오른쪽 위 결과물 재생창 (Inset.tsx)
- 쓰는 곳: 출연자가 자기 결과물(쇼츠·광고 영상·사이트)을 말하는 동안, 얼굴을 보이며 결과를 같이. 한 편 2~4번, 2~10초.
- props: `{"type":"pip","t0":12.4,"t1":18,"src":"short1.mp4","w":1080,"h":1920,"label":"직접 만든 쇼츠"}` (선택 `srcStart`·`side`:"left"·`face`:{x,y,r})
- 자리: 가로 672x378 / 세로 높이 560. 오른쪽 위 y 96(성과 고지 34~72 아래), 왼쪽은 로고 밑 태그(≈145) 아래 160. 얼굴 원(기본 960,380 반지름 200, 원본 px — 카메라 확대·이동 반영, t0 와 가운데 시각)을 덮으면 멈춤.
- 같이 못 씀(멈춤): brand·step·timecall·myth·badge(오른쪽 위), 옆 패널류(checklist·stack·countlist·digits·bars·growth·table·compare·flow·chips·numswap…), 화면 덮는 것(quad·canvas·split·blurfill·define·punch·yearroll·pricetag·promptcard), burst·scan·다른 pip. **같이 써도 됨**: dict·teaser·namecard·질문 바·성과 고지(combo_* 정지 화면으로 확인). 단 dict 카드·teaser 띠가 창(라벨 포함, `pipBox`)에 12px 안으로 닿으면 dict·teaser 쪽이 멈춘다(`pipOver`): 질문 바로 카드가 54 올라간 경우, 세로 pip.
- 라벨: 창 아래 끝에 걸친 남색 알약 34→24px, 창 폭−40 안.

### 2.2 quad — 4분할 + 가운데 얼굴 원 (Inset.tsx)
- 쓰는 곳: "이렇게 4개를 만들었어요"처럼 결과물 여러 개를 한꺼번에, 또는 현장 4앵글. 한 편 1번, 5~15초(레퍼런스 10~19초).
- props: `{"type":"quad","t0":40,"t1":52,"items":[{src,w,h,srcStart?,label?} x4],"face":{"x":935,"y":355,"r":200}}` (선택 `bg`)
- 자리: 칸 위 112(로고 아래), 아래 = 자막 줄 위(intro 840·hook 745, 질문 바 있으면 −54) → 자막이 칸을 가리지 않는다. 세로 결과물은 칸 안에 contain(검은 여백). 얼굴 원 = 인물 영상을 다시 그려 face 가 원 가운데에 오게 자른 것.
- 같이 못 씀: 질문 바·성과 고지·가림·xfade 말고 전부. body(화면 녹화 강의, 오른쪽 아래 얼굴 원) 금지 → split. 4개가 아니면 멈춤(1~2개는 split).

### 2.3 dict — 사전 카드 (Lookup.tsx)
- 쓰는 곳: 본편 중간에 전문 용어(RPA·CPC·어필리에이트)를 말했는데 풀이가 없거나 빠를 때, 그 말 직후 3~6초. 한 편 3~5번.
- props: `{"type":"dict","t0":31.2,"t1":36,"term":"RPA","en":"Robotic Process Automation","mean":["반복 업무를 프로그램이 대신 하는 것"],"src":"정보통신용어사전"}` (선택 `name` 머리 띠 글, `side`, `face`)
- 검사: term 은 말한 말. 뜻은 말한 말이거나, 사전 문장이면 `src` 필수. 읽을 시간 1초 + (용어+뜻 글자 수)/12초 이상(1차 렌더 dict_long 3.5초 구간이 4.5초 필요로 실제로 멈춤 → 6초로), 10초 이하.
- 자리: 얼굴 반대쪽(body 는 왼쪽, 그 밖 오른쪽, 가장자리 60), 아래 끝 hook 335·intro 240·body 200(+질문 바 54) = 자막 줄 위. `face` 를 주면 덮는지 검사(기본은 검사 안 함 — 기본 얼굴 원으로 검사하면 뜻 2줄 카드가 늘 걸려서. 아래 6절).
- 같이 못 씀: 아래 띠(tip·ifthen·typed·sumtype·blank·aside·namecard·scorebar·hookline·capchip)·옆 패널류·화면 덮는 것·burst·bigtype·krw·xmark·myth·scan·다른 dict. pip·teaser 와는 됨.

### 2.4 teaser — 끝까지 보면 주는 보상 잠금 카드 (Teaser.tsx)
- 쓰는 곳: 서론 30초 안, 출연자가 끝에 줄 보상(프롬프트·템플릿·자료)을 **실제로 예고할 때** 한 번 4~8초. 줄 때 `open` 으로 한 번 더 1~2초(자물쇠가 열리고 초록 테두리).
- props: `{"type":"teaser","t0":62,"t1":70,"title":"AI스러울 때 보내는 프롬프트","items":[{"text":"개념","t":62.3},{"text":"도구 고르기","t":63.1},{"text":"실습","t":64}],"when":{"text":"맨 마지막에","t":66.2}}` (선택 `cardT`·`open`:{t})
- 타이밍: 선 0.6초에 그려짐, 점은 각 t 에서 0.25초 팝, 카드는 cardT(기본 t0+0.6) 스프링, when.t 에 자물쇠 0.8초 흔들림(9°, 주기 0.16초) + 주황 칩.
- 검사: 제목·점·when 은 말한 말, 점 0~4개 시간 순, 2~12초, open.t ≥ t0+1. 아래 띠·옆 패널류와 같은 시간이면 멈춤. **안 쓰는 곳: 말하지 않은 보상, 끝에 실제로 주지 않는 것.**

### 2.5 scan — 돋보기 검수 → 승인 (Scan.tsx)
- 쓰는 곳: "검수(심사)를 거쳐서 → 승인이 났다"를 말할 때(애드센스·스마트스토어·블로그 광고·앱 심사). 화면 녹화·캡처 위 한 번, 3~6초.
- props: `{"type":"scan","t0":80,"t1":86.5,"x":560,"y":260,"w":800,"h":460,"ta":84.9,"label":"승인","wait":"검수 중"}` (x·y·w·h = 원본 px, 카메라를 따라감. 선택 `lens`·`zoom`)
- 타이밍: t0+0.25 ~ ta−0.25 에 돋보기가 가로 세 번 훑음(양 끝 느리게, 코사인), 그 아래 화면을 1.8배로 다시 그림. ta 에 돋보기 0.15초에 사라짐, 테두리 0.2초(레퍼런스 두 프레임 전환 + 0.2초 잦아듦)에 한 바퀴, 칩 '✓ label' 0.25초 팝. **ta = "승인"을 말하기 시작한 시각 − 0.5초**(레퍼런스: 승인 화면 83.63초, "승인이" 84.14초), t0 = "검수"를 꺼내는 문장 첫 단어 시각(레퍼런스: "네이버가" 78.68 → 돋보기 78.80).
- 검사: label 은 ta ±3초 안 말, wait 는 t0~ta 안 말, ta ∈ [t0+1.2, t1−0.6], 상자가 t0·ta·t1 카메라에서 화면 안·200x120 이상, 화면 덮는 효과와 같은 시간이면 멈춤. 형광펜·설명 라벨과는 됨(combo_scan_marker).
- 주의: 돋보기 안은 인물 영상 층을 다시 그린 것이라 **가림(redact) 아래 원본이 보인다** → 가린 곳 위로 상자를 잡지 않는다.

## 3. 시험 결과 (실제로 돌린 출력)

이전 코드 없이 먼저 돌려 실패 확인(4개 모두 `ENOENT …Inset.tsx/Lookup.tsx/Scan.tsx/Teaser.tsx`) → 만든 뒤 통과. 고친 뒤 다시 돌린 출력:

| 명령 (lab 폴더에서) | 출력 | 무엇을 보나 |
|---|---|---|
| `node tests/test_inset.mjs` | `test_inset ok 672x378x34 315 619x348 209 534` | pip 크기·라벨 34px, 세로 폭 315, quad 칸 619x348·원 209, hook 칸 534. 겹침·얼굴(카메라 1.6배)·말 안 한 라벨·시간·body·개수 → 멈춤. pip 등장 곡선(¼·½·¾ = 0.185·0.411·0.680), pip+dict·teaser 허용 |
| `node tests/test_lookup.mjs` | `test_lookup ok 635 297 64 34 30 23 2.67` | 카드 635x297, 용어 64·뜻 34px, 긴 뜻 30px 2줄, 긴 원어 23px, 읽을 시간 2.67초. 말 안 한 용어·src 없는 뜻·tip 겹침·10초 초과 → 멈춤 |
| `node tests/test_scan.mjs` | `test_scan ok 0.500 2 800 1040 30` | ta+0.1초 테두리 0.5, 훑는 방향 바뀜 2번, 카메라 1.3배 상자 1040, 칩 30px. 화면 밖·작은 상자·말 안 한 label/wait·ta 범위 → 멈춤 |
| `node tests/test_teaser.mjs` | `test_teaser ok 40 28 283 560 31 1460` | 제목 40·점 글 28px, 점 간격 283, 카드 560, 긴 제목 31px, body 띠 폭 1460. 순서·개수·말 안 한 글·open 범위 → 멈춤 |

- 시험 편집기에서 `tsc --noEmit --strict --jsx react-jsx --moduleResolution bundler --module esnext --target es2022 --skipLibCheck src/index.ts` exit 0 (teaser 넣은 뒤, pip 고친 뒤 다시).

## 4. 렌더 확인 (RENDER.lock, CUDA_VISIBLE_DEVICES=-1)

- 최종 렌더: `fx3/run_final.sh` 한 번에(잠금 09:11:10~09:23:54, 764초), 4개 효과 파일을 마지막으로 고친 09:11:07 뒤 번들. 로그 `fx3/render6.log`. 연속 프레임 6구간 + 정지 화면 36구간 × 5시각(0.5·1.2·2.0·2.8·3.4초).
- 정상 27구간 ok(pip·pip_left·pip_vert·pip_qbar_disc·quad·quad_hook·dict·dict_long·dict_body·dict_hook·scan·scan_zoom·scan_body·teaser·teaser_open·teaser_body·teaser_hook_qbar·combo 4개 + 연속 6). 일부러 틀린 10구간은 모두 뜻한 말로 멈춤: of_pip_face("얼굴 원(1216,476 반지름 320)을 덮습니다"), of_pip_words, of_quad_body, of_quad_clash(checklist), of_dict_tip, of_dict_words, of_dict_pip("카드(1225,489 635x297)가 같은 시간 pip 창에 닿습니다"), of_scan_offscreen("상자(-96,-20 2112x832)가 화면 밖"), of_scan_words, of_teaser_words.
- 눈으로 본 것(시트 `fx3/work/sheet_<구간>.jpg`, 레퍼런스 나란히 `fx3/work/compare_ref.jpg`): 글 넘침·잘림 없음, 자막과 안 겹침. 2차 렌더에서 combo_pip_dict(질문 바)에 pip 라벨과 사전 카드가 6px 겹친 것을 보고 `pipOver` 검사 + 시험 + of_dict_pip 구간을 넣음 → 최종에서 combo_pip_dict(질문 바 없음) 간격 정상.
- 남은 눈 확인 사항: teaser_body·dict_body 는 화면 녹화 글을 덮는다(자동 검사 없음, 쓰는 사람이 빈 곳에). teaser hook 띠 위 끝이 턱 근처.

### 4.1 움직임 곡선 — 레퍼런스 → 모델 → 렌더 (프레임별)

| 움직임 | 레퍼런스 곡선 맞추기 (RMSE, 진행률 0~1) | 렌더 vs 코드 모델 | 렌더 vs 레퍼런스 | CSV |
|---|---|---|---|---|
| pip 등장(31프레임) | 직선 0.071, ease-in-out 0.156, 스프링 최선 0.163(안 맞음), **cubic-bezier(0,0,.5,.3) 0.008** | 40프레임 RMSE 0.0015 · 최대 0.0034 | 31프레임 RMSE **0.0082** · 최대 0.0132 | `fx3/curve_pip_ref.csv`, `curve_pip.csv` |
| pip 퇴장(31프레임) | 직선 0.061, ease-out quad 0.124, 스프링(1,20,10) 0.048, **cubic-bezier(.15,0,0,.25) 0.012**(0.05 격자, `fit_out.json`) | 40프레임 0.0015 · 0.0036 | 31프레임 **0.0117** · 0.0332 (처음 직선으로 넣었을 때 0.062 · 0.099 → 곡선 바꿔 재렌더) | 같음 |
| dict 자리 잡기(4프레임) | 레퍼런스는 면적만(px 못 잼) → 모델 translateY 26→0·scale .96→1, bezier(.16,1,.3,1) 0.13초 | 10프레임 카드 위 끝 y RMSE **0.12px** · 최대 0.36px (635→605→600→599) | 못 잼 | `curve_dict.csv` |
| scan 돋보기 경로 | 레퍼런스는 면적만(경로 px 못 잼), 길이 4.8초·끝에서 느려짐만 맞춤 | 63프레임 렌즈 중심 RMSE **0.46px** · 최대 1.68px | 못 잼 | `curve_scan.csv` |
| scan 승인 테두리 | 두 프레임 전환 + 0.2초 잦아듦 → 직선 0.2초 | 그려진 비율 18프레임 RMSE **0.021** · 최대 0.067 | 못 잼 | `curve_scan_border.csv` |
- 그림: `fx3/work/curve_pip.png`(회색 레퍼런스·파랑 모델·빨강 렌더). 재현 코드: `fx3/measure.py`·`measure_border.py`·`fit_ref.py`·`fit_out.py`·`plot.py`.
- pip 밝기 곡선은 창 안 B롤 변화가 섞인 값이라 0.01 수준 오차는 측정 잡음과 구분이 안 된다(추정).

### 4.2 언제 (말과의 시간차, 레퍼런스 받아쓰기 `lab-work/<ID>/words.json`)
- scan: 돋보기 시작 78.80초 = "네이버가"(78.68) +120ms / "검수를"(79.14) −340ms. 승인 화면 83.63초 = "승인이"(84.14) **−510ms**(말보다 먼저). → ta = "승인" 시작 −0.5초.
- pip: 등장 시작 4.37초(131프레임), 다 나타남 5.33초 = "영상을"(5.12) 근처, 창 안 첫 컷 5.10초. 퇴장 시작 15.0초 = "설치되어"(15.20) −200ms — 화제가 설치 안내로 바뀌는 문장 중간(정보 전환).
- dict: 113.45초 컷 = "정답은"(112.42) +1.03초 / "매일매일."(113.70) −250ms → 답 단어 직전에 카드.
- teaser(V2FF): 화면 전환 60.23초 = "그리고 오늘 영상에도 선물이"(60.00~61.48) 사이, "끝까지"62.58·"맨 마지막에"63.74~64.30 은 그 뒤 → 띠는 "선물" 문장 시작에 열고, when 칩은 "맨 마지막에" 시각.
- quad(yo73): 30.40초 컷 = "냄새도"(30.02) +380ms, 끝 40.27초 = "팀이"(40.36) −90ms — 문장 경계가 아님(편집 컷에 맞춤).
- 표본 1편씩이라 경향일 뿐이다. 주기적 줌은 넣지 않았다(이번 효과에 카메라 줌 없음; scan 의 1.8배는 렌즈 안).

## 5. 등록 방법 (메인 세션이 install_effects / wings-effects.patch 에 넣을 것 — 나는 안 고침)

새 파일 4개를 `editor/src/wings/` 에 복사: `Inset.tsx Lookup.tsx Scan.tsx Teaser.tsx` (lab/effects/wings/). Lookup·Scan·Teaser 는 Inset 의 `clash`(Scan 은 `MainLayer` 도)를 가져다 쓴다. Wings.tsx 변경은 `D:/video-lab-work/night1229/fx3/wings_fx3.diff`(53개 설치본 fxreg/inst/i53 = ed53 Wings.tsx 대비 47줄, `patch -p1` 로 적용 확인):
1. import: `{Pip, Quad} from './Inset'`, `{Dict} from './Lookup'`, `{Scan} from './Scan'`, `{Teaser} from './Teaser'`.
2. derive: `const clips = …holdClip…` 줄을 evs 계산 **앞으로** 옮기고(멈춤 구간이 있는 클립도 얼굴 원·돋보기가 같게), `pip·quad·dict·scan·teaser` → `{...e, _style, _bars, _words: o.words, _evs: [...p.events, ...add], _clips: clips}`.
3. EVENT: `pip: Pip, quad: Quad, dict: Dict, scan: Scan, teaser: Teaser`.
4. ORDER: `'redact'` 뒤 `'quad'`(맨 아래: 화면 전체 바탕), `'ring'` 뒤 `'scan'`, `'callout'` 뒤 `'pip'`, `'tip'` 뒤 `'dict', 'teaser'`.
- plan_effects 쪽 제안(내 파일 아님): quad 를 "가운데 전체" 배타, pip 을 오른쪽 위 배타 목록에, dict·teaser 를 아래 띠 배타에. docs/EFFECTS.md 표에 2절 쓰는 곳/안 쓰는 곳.

## 6. 한계 · 확인 못 한 것

- 레퍼런스는 효과마다 1~2편. 곡선은 평균 밝기(창 넓이 12% 안의 변화가 화면 전체 평균에 섞인 값)로 잰 것이라 창 안 B롤 움직임이 섞인다(등장 중 153 프레임 컷은 앞뒤 변화량 평균으로 바꿈).
- dict 기본은 얼굴 검사 없음: 기본 얼굴 원(960,380 r200)으로 검사하면 뜻 2줄 카드(높이 ≈370)가 늘 걸린다. 인물이 오른쪽에 치우친 화면에서는 face 를 주거나 side 를 바꾼다.
- teaser·dict 는 hook 에서 띠·카드 위 끝이 턱 높이(≈y 480)까지 올라온다 — 얼굴이 낮은 화면이면 쓰지 않는다(자동 검사 없음).
- quad·scan 의 인물 영상 다시 그리기(MainLayer)는 컷 전환(xfade)의 확대·디졸브를 따라 하지 않는다(shortcut 주석). 정지 화면은 xfade 없이만 봤다.
- 실제 출연자·실제 결과물 소재로는 안 했다(합성 시험 소재). 소리·음성 타이밍은 들어 보지 않았다(받아쓰기 words 는 시험용으로 만든 값).
- 렌더 속도: stills.mjs(장마다 브라우저 새로) 7초/장 → stills2.mjs(브라우저 하나) 4~5초/장, 연속 프레임은 seq.mjs(renderFrames 동시 4).
