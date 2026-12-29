# 검사 도구 한눈에 보기 (QC)

> 이 문서는: AI윙스랩 편집 결과를 렌더 전·후에 검사하는 도구 6개와 소리 측정을 한 번에 돌리는 `analyze/qcall.py` 사용법, 형식별 옵션, 각 도구가 잡는 것·못 잡는 것(측정된 성능 수치)을 모은 것이다. 수치 출처는 각 줄 끝의 research/findings 문서. (qcall, 2026-12-29)

## 1. 사용법

```
python analyze/qcall.py <시스템>/jobs/<날짜>                                   # 렌더 전 (props·원본만)
python analyze/qcall.py <시스템>/jobs/<날짜> --mp4 <완성>/<날짜>/<날짜>_최종.mp4  # 렌더 전 + 렌더 후
  [--format auto|lecture|travel] [--out DIR] [--jobs 2] [--skip subqc,ghostqc] [--timeout 3600] [--reuse] [--asr [small]]
```
- 결과: `<out>/qcall.md`(심각도순 표: 시각·심각도·도구·무엇·고치는 법 + 도구별 실행 상태·초), `<out>/qcall.json`, `<out>/tools/`(도구별 원래 json·log, overlapqc 후보 프레임 jpg).
- out 기본값: `QCALL_OUT` 환경 변수 > `lab/../lab-work/qcall` 아래 `<job 이름>`. 보고서에는 영상 문구가 들어가므로 lab 안(git)에 두지 않는다.
- 도구마다 별도 프로세스로 돈다. 하나가 죽거나 시간을 넘기면 보고서 '도구 실행' 표에 `fail` 과 오류 끝 두 줄이 적히고 나머지는 끝까지 돈다.
- 30초마다 실행 중인 도구와 경과 초를 찍는다. `--jobs` 는 동시에 돌릴 도구 수(PC 공유 규칙상 기본 2).
- subqc 띠 대조 자막이 10% 미만이면 도구 실행 표에 `원본에 원고 자막 없음(띠 대조 생략, c/n 줄)` 로 적는다(실패가 아니다. 12-28-19 는 쓴 원본 구간에 원고 자막이 없어 0/290).
- `--reuse`: 도구를 다시 돌리지 않고 `tools/` 결과만 다시 묶는다(심각도 표·묶기 규칙을 바꿨을 때).
- `--asr [모델]`: subqc 에 `--asr` 를 넘긴다(기본 끔). CPU faster-whisper small 로 job 클립 소리를 받아써(편당 약 5~7분) 완성본 받아쓰기(job 의 heard.json)와 투표한다. heard.json 은 렌더 뒤에 생기므로 렌더 후에만 의미 있다(렌더 전엔 card 후보만 더함). 공유 규칙의 CPU_ASR 잠금은 부르는 쪽이 잡는다.
- GPU 를 쓰는 단계는 없다. cutaudit `--asr`(CPU Whisper)·vlab words 는 넣지 않았다(보고서에 '건너뜀').

### 무엇을 언제 돌리나
| 단계 | 도구 | 필요한 것 | 걸린 시간(실측 2편, 아래 4절) |
|---|---|---|---|
| 렌더 전 | propsqc(원본 장표 프레임 포함) | props.json, 원본 | 73~107초 |
| 렌더 전 | cutaudit jobs | props.json, 원본 소리, stt | 5~24초 |
| 렌더 전 | ghostqc | props.json subs, 원본 소리, stt, heard.json(있으면) | 2~20초 |
| 렌더 전 | subqc | props.json subs, 원본 하단 원고 자막(Windows 내장 OCR), 원본 stt | 333~706초(띠 OCR, 캐시 있으면 수 초). 원고 없는 검사 lex·rule·drop 은 늘 돈다(1초 안팎) |
| 렌더 후(선택) | subqc --asr (`qcall --asr`) | 위 + heard.json | 12-28-19 409초(띠 OCR 캐시 있음, CPU small) |
| 렌더 후 | overlapqc + 형식 옵션 | 완성 mp4 | 9.4분 영상 79~103초, 19분 영상 221~283초 |
| 렌더 후 | transqc --job | 완성 mp4, job, 원본 | 29~124초 (전 프레임 192x108 디코드 + 후보마다 원본 3초) |
| 렌더 후 | cutaudit --final | 위 + 완성 mp4 | 9~14초 |
| 렌더 후 | 소리 LUFS/TP (engine/loudness.measure) | 완성 mp4 | 3~7초 |

`--mp4` 가 있으면 cutaudit 은 `--final` 한 번만 돈다(렌더 전 판정을 포함한다).

## 2. 형식 판별과 형식별 옵션

`--format auto`: 클립 원본의 `catalog.json` group 길이가 가장 긴 것이 `travel` 이면 travel(여행쇼핑), 아니면 lecture(농수산·썰·토스 강의).
catalog 를 못 읽으면 테마 이름: k7 탑승권·k8 엽서·k9 지도 핀·k10 사진 앨범·k11 호텔 키카드·t10·t11(여행 오렌지·민트) = travel.
테마만으로는 못 가른다: k1~k6 은 12-19-07~12-21-19(여행 원본)와 12-21-21~12-26(농수산 원본)에 둘 다 쓰였다.

| 형식 | overlapqc | 배지 후보(overlapqc·propsqc badge) | propsqc card_small | subqc | 근거 |
|---|---|---|---|---|---|
| travel | `--sub-swap` (폭이 바뀌는 자막 상자 교체 제외) | info 로 내림 | medium | 원본에 원고 자막이 없는 편이 많아(12-28-19 띠 대조 0/290) lex·rule·drop 이 주력. 렌더 후 `--asr` 권장(12-28-19 자막 항목 5/9 → 9/9) | 여행 3편 overlap 틀림 34 → 약 14, 맞음 10곳 유지. 배지 맞음 0/5(위쪽 진행 탭 막대 오인) — 2026-12-23_qc_tuning.md 3차, 2026-12-29_travel_qc_tools.md. card_small 여행 5편 20개 중 맞음 15·애매 5·틀림 0 — 2026-12-29_propsqc_fonts.md 2차 |
| lecture | `--max-rin 0.95` (녹화 창 안 변화 제외) | low | info | 원고 자막 띠 대조 + lex·rule·drop | AI윙스랩 9편에서 지운 4개 전부 틀림, 진짜 가림 최대 0.85. 여행 형식에서 켜면 맞은 가림(0.96·0.98)을 지운다 — 2026-12-23_qc_tuning.md. card_small 강의 10개 중 맞음 0(녹화 화면 속 작은 UI 글자) — propsqc_fonts 2차 |

공통: transqc 는 언제나 `--job`(원본 대조, 원본 유래 = tier S). propsqc 는 원본 장표 프레임까지 본다(`--no-src` 는 1초 안에 끝나는 로고·넘침만 검사 — 급할 때 손으로).

## 3. 각 도구가 잡는 것 · 못 잡는 것 (성능 수치)

qcall 심각도: 도구가 등급을 내면 그대로(cutaudit·ghostqc), 없으면 아래 '정밀도'로 정한 값(`qcall.SEV_MAP`). info 는 보고서 끝 접힌 표에만.

shout·punch·qcard 아래 숨어 화면에 안 나오는 subqc 자막 후보는 low + `(숨은 자막)` 으로 적는다. 아래 4절 실측은 3차 규칙 전 값이다.

| 도구 · 종류 | 잡는 것 | 성능(측정) | 못 잡는 것 / 오탐 | qcall 심각도 |
|---|---|---|---|---|
| cutaudit 나감·들어옴 | 말끝 잘림, 다음 말 조각 물고 나감, 첫소리 잘림, 앞말 조각, 앞 문장 끝말로 시작 | 사람 정답 51곳 medium 이상 51/51, 고칠 값 ±0.05초 49/51, "그대로" 42곳 중 오탐 1 (2026-12-29_cut_misses.md). 여행 3편 medium 이상 8 중 맞음 6 (travel_qc_tools) | 배경음악 깔린 원본(바닥이 안 내려감), 원본 자체에 컷 많은 화면 녹화. 컷 직전 0.2~0.3초 −15dB 말 조각 2곳 놓침(여행 28편, 12-29 고침 전) | 도구 판정 |
| cutaudit --final lag | 완성본 소리가 편집 목록과 0.04초 넘게 어긋남 | 정답 자료 없음(합성 시험만) | 클릭·이음 크기(pre60/post60)는 보고서에 안 올림 | medium |
| cutaudit 머리M · 머리T | 들어옴 머리: M 첫 음절 잘림, T 앞 단어 꼬리 + 쉼 뒤 첫말 (끄기 `CUTAUDIT_HEAD=0`, 편집 동작은 안 바뀜) | 빌드 cut start 1464곳 보고 14 모두 맞음(문턱을 같은 표본에서 정해 낙관적). held-out 공개 12편 118곳 오탐 0·재현 0/1 (2026-12-29_qc_head.md, 아래 손질 전). 12-29 밤 T 손질(T2·T3 쉼 최소 0.3 → 0.2초, stt 단어 시작 여유, 0.5초 넘는 꼬리도 검사): 흉내 머리 200곳 T 재현 13/65 → 19/65, 오탐 0, judge_in B 와 합쳐 82% → 91%(같은 표본이라 낙관적). 공개 머리 310곳 새 보고 2곳 둘 다 참. M 은 흉내·자연 351곳에서 보고 0(정답 41곳이 모두 검사 영역 밖이라 영역 안 재현율은 못 잼) (2026-12-29_qc_head_recall.md). 규칙에 안 쓴 편(12-28-19) 머리 88곳: 보고 0, T 3곳 모두 놓침, 그 3곳은 judge_in 이 잡음(단 judge_in 손질에 쓴 자리, qc7 점검) | 배경음악 원본(자연 표본 0/12), 쉼 0.2초 미만(T1 은 0.25초), 0.41초보다 짧은 꼬리(judge_in B 몫 — 머리T 0건을 '문제 없음'으로 읽지 말 것) | 도구 판정(M high, T medium, 받아쓰기 근거 있으면 high) |
| ghostqc | 자막에 남은 유령 단어(클립 소리 범위 밖 말), 자막만 먼저 뜸(early), 끝 일부 잘림(partial) | 여행 3편 검수 확정 유령 6/6, 추정 24곳 판정 23/24 일치, 농수산 5편 40곳 중 39곳이 사람이 끝을 늘린 자리 (cut_misses) | TEXT_FIX 로 크게 바뀐 단어(못 맞춰 빠짐), 배경음악 깔린 원본 | 도구 판정(ghost 확정 medium, 추정·early low, partial medium) |
| ghostqc head · dup | 시작 쪽 유령: 클립 시작 전에 말한 문장 끝말, 받아쓰기 되풀이 (끄기 `--no-head`) | 6차 14편 P 11/13, R 11/13(같은 표본). 7차·공개판 각 22편 보고 0 (qc_head). 12-29 밤부터 홀로 선 '다'(부사)는 안 잡음: 흉내 표본 정밀도 18/23 → 17/18, 참 1곳 잃음. 되살린 마지막 말이 문장 끝말일 때 재현 18/21, 유령 전체로는 18/73 (qc_head_recall) | 문장 끝말이 아닌 유령, stt 끝이 이른 자리는 진짜 첫말을 잡을 수 있음 | medium |
| propsqc card_text | 카드(외침)·오해 카드(myth, detail.what=myth)가 장표 글자를 덮음 | 여행 3편 본 11 중 맞음 10 (travel_qc_tools). 12-23~27 검수 high 13/13 (overlapqc.md 2차). myth 새 후보 3 중 맞음 3 (propsqc_fonts 2차) | 생성 장면(scene) 안 글자, 애니메이션 중간 상태(k9 pin 카드 낙하 중 가림 — 12-27-19 3곳) | medium |
| propsqc card_small | card_text 문턱 밑이지만 작은 글줄(1080 기준 20~30px: 단계 설명·표 행·사진 캡션)을 덮음 | 여행 3편 사람 검수 카드 겹침 15/23 → card_small·myth 추가 뒤 19/23. 여행 20개 중 맞음 15·틀림 0, 강의 10개 중 맞음 0 (propsqc_fonts 2차) | 장표 맨 아래 출처·각주 한 줄(폭/높이 >20)은 일부러 뺌 | travel medium, lecture info |
| propsqc logo · overflow | 로고가 글자 상자와 겹침, 글줄·카드·자막이 줄 폭·화면 밖으로 넘침 | 명조 글줄 잘림 10/10(오탐 0/4), 12-24 logo 22구간 모두 실제 가림(완성본 로고 자리 1,858장 실측, propsqc_fonts 2차) | 대체 글꼴(맑은 고딕) 글자 폭은 추정 | high |
| propsqc crop_clip | 확대 창 가장자리가 장표 글줄을 자름 | 여행 본 23 중 맞음 22, 대부분 low. 27편 크롭 잘림 3곳 놓침 | 1샘플(1초)만 걸친 것은 버림 | low |
| propsqc badge · sub_text | 원본 장표 배지 붙음 / 자막 상자가 장표 글자 덮음(참고용) | 여행 badge 0/2, sub_text 0/3, overflow 1 틀림 (travel_qc_tools) | — | badge low(travel info), sub_text info |
| overlapqc overlap | 덮개(카드·배너·자막)가 글자 위에 올라옴 | 검수 high 13/13(12-23~27), 9편 틀림 104 → 49(3차). 여행 정밀도 32% → `--sub-swap` 약 53% (qc_tuning) | 덮개와 장표가 같이 나타나 같이 머무는 가림, 녹화 화면 변화·자막 교체 근처 오탐, 장표 빌드 | medium |
| overlapqc clip | 글자가 화면·패널 끝에서 잘림 | 여행 23 중 맞음 12(52%) | 장표 빌드 중 빈 칸, 의도한 초점 확대, 의도된 녹화 crop | low |
| overlapqc badge | 번호 원이 제목 첫 글자에 붙음 | AI윙스랩 배지·녹화 잘림 정답 13/14(gt_extra, clip 과 합친 수), 여행 0/3 | 6r 안에 붙은 단계 배지 디자인 | low(travel info) |
| transqc A | 검은·빈 프레임, 디졸브 중 어두운 판, 확대 뒤 튐 | 사용자 정답 12/12(같은 자료로 문턱 조정, 독립 검증 아님). --job 로 9편 A+A2 194 → 120, 내려간 74 판정 틀림 0 (transqc_source) | 밀기 전환 비침과 정상 밀기 구분 못 함, 매우 느린 확대 뒤 pop | medium |
| transqc A2 | 카드 번쩍(칸 3개 이상 번쩍 뒤 되돌아옴) | 남은 A/A2 120 중 문서 판정 맞음 32·low 15·틀림 7 | 시연 녹화 안 변화(원본이 없으면 대조 못 함) | low |
| transqc B·C·S | 짧은 장면(약함) / 원본 유래 | B·C 맞음 약 1/5, 여행 A/B/C 본 11 중 맞음 5(대부분 low) | — | info |
| subqc 띠 대조 (replace·extra·missing) | 자막 표기 ≠ 원본에 박힌 원고 자막(숫자·영문·낱말 오기, 빠진 말) | 2026-12-29_subqc.md: 원고 자막 박힌 편에서 알려진 오기 8/8, 검수 항목 12/14, 틀린 후보 8/30 | 띠 대조 자막이 10% 미만이면 후보를 버림(2편 31/31 틀림, subqc_3cha). 원본 자막이 없는 구간·편(12-28-19 0/290줄), OCR 오독(세 읽기 합의로 거름) | num medium, 나머지 low |
| subqc lex · rule | 브랜드·외래어 사전(23개)과 자모 1~2개 다름, '-엇-'·에요/예요·-구요·수 범위 '5 -6억'·줄 첫머리 조각 | 22편 lex·rule 8/8 맞음 (subqc.md 2차). 3차 강의 9편 lex 5/5, rule 19/19 (subqc_3cha) | 사전에 없는 고유명사. lex_space(띄어쓰기만 다름)는 low | medium (lex_space low) |
| subqc drop | 클립 시작에 걸친 stt 첫 낱말이 자막에서 빠짐(렌더 전) | 22편 104곳 중 100곳이 완성본 받아쓰기에 있음(3차 전). 3차 뒤 강의 9편 8/8(숨은 자막 자리는 안 냄) | 편집이 일부러 자른 말도 나옴(틀림 2/여행 5편) | medium |
| subqc split | 한 낱말·한 수가 두 자막 줄로 쪼개짐 | 22편 8곳 모두 쪼개짐 (subqc_3cha) | 사전에 없는 낱말 | low |
| subqc asr_num (`--asr`) | 받아쓰기 하나라도 자막과 다른 수를 들음 | 강의 9편 2/4(표본 작음) | 받아쓰기 쪽이 틀리는 경우 | medium |
| subqc asr · asr_missing · asr_extra · card (`--asr`) | 받아쓰기 둘(heard + CPU small)이 같게 들은 자막 차이, 카드 낱말과 다른 자막 어절 | 12-28-19 검수 자막 항목 9/9(기본 5/9, small 만 6/9). 여행 5편 후보 146 중 틀림 5·판단 불가 6(판정 대부분 다른 받아쓰기·ghostqc 와의 일치). 3차 강의 9편 asr 4/53·asr_missing 10/21·asr_extra 3/3(판단 불가 1·0·5) | 받아쓰기 둘이 같이 틀리는 말, 렌더 전(heard 없음)엔 asr 안 나옴. asr_extra 는 대개 ghostqc 유령 단어와 같은 자리 | low (lecture 의 asr 는 info) |
| 소리 LUFS/TP | 통합 음량, 트루 피크 | 목표 −14 LUFS ±0.3, TP ≤ −1.5 dBTP (presets/audio/deliver-remotion-14.json) | 짧은 구절 음량 점프, 배경음 계단(2026-12-29_travel_audio.md) — qcall 에 없음 | 1 LU·−1.0 dBTP 넘으면 medium, 아니면 low |

어느 도구도 못 잡는 것(2026-12-29_travel_qc_tools.md 3절): 오버레이가 풀샷 얼굴 위에 남음, 0.6초 미만 말 조각 클립, 장표 글자 vs 자막 고유명사 대조(subqc `--screen`·`--asr` card 가 일부 — qcall 은 `--screen` 을 켜지 않음). 카드 글자 자체의 띄어쓰기 오기(자막이 아님).

## 4. 묶기와 실측 (2026-12-29)

- 묶기: 후보 시각(t0)이 1.5초 안에 이어지거나 같은 편집점(클립 키@원본 끝 초 — cutaudit 나감·끝과 ghostqc)이면 한 묶음. 묶음 심각도 = 안의 최댓값, 표는 심각도 → 시각 순.
- 실제 실행 결과·단독 실행 대조·시간: 아래 표 (보고서 본문은 영상 문구가 들어가 `D:/video-lab-work/night1229/qcall/run/` 에만 있다).

실행: 2026-12-29, CPU 만, `--jobs 2`, 다른 직원 작업과 PC 를 나눠 쓰는 중(시간은 ±50% 흔들린다 — 같은 도구가 두 번 실행에서 60초/124초).
도구 코드는 qcall 실행과 단독 실행 때 md5 가 같았다(`D:/video-lab-work/night1229/qcall/md5_qcall_run.txt`, `solo/<편>/md5_*.txt`).
propsqc 는 props3 판(lab 6a6cf94, card_small·myth 추가)으로 두 편만 CLI 로 다시 돌려 `run/<편>/tools` 에 덮고 `--reuse` 로 다시 묶었다(표의 propsqc 시간은 처음 실행 값, 12-28-19 다시 돈 시간 86초). 나머지 5개 도구 결과는 처음 실행 그대로.

| 편 | 형식(자동) | 도구 후보 수 propsqc/cutaudit/ghostqc/subqc/overlapqc/transqc | 단독 실행 후보와 대조 | 묶음 (high/medium/low/info) | 여러 도구 묶음(info 제외) | qcall 시간 | 단독 7개 차례로 합 |
|---|---|---|---|---|---|---|---|
| 2026-12-28-19 (여행, 9.4분) | travel (원본 group travel) | 26 (card_small 2) / 8 / 42 / 0 (원고 자막 대조 0/290줄) / 9 / 21 | 6개 도구 모두 빠짐 0·더함 0, md 표 행 = json 후보 | 94 (3/15/52/24) | 9 | 390초 | 541초 |
| 2026-12-24 (강의, 19.1분) | lecture (원본 group farm) | 54 (card_small 0) / 6 / 5 / 15 (24/544줄) / 12 / 126 | 6개 도구 모두 빠짐 0·더함 0, md 표 행 = json 후보 | 142 (25/21/25/71) | 13 | 553초 | 1200초 |

- 대조 방법: 도구마다 CLI 를 같은 옵션으로 따로 돌린 결과(`solo/<편>/<도구>.json`)의 후보 시각 목록과 qcall.json 의 같은 도구 후보 시각을 ±0.01초로 1:1 맞춤(`D:/video-lab-work/night1229/qcall/compare.py`, 출력 `compare_<편>.txt`).
- 다른 기록과 맞음: 12-24 transqc --job 뒤 A+A2 17개 = 2026-12-29_transqc_source.md 표의 12-24 '이후 A+A2' 17. 12-28-19 transqc 후보 21 = travel_qc_tools 의 28편 A/B/C 21.
- 시간 대부분은 subqc OCR(368초·540초)과 overlapqc(103초·221초). 원본에 박힌 원고 자막이 없는 여행 편은 띠 OCR 이 6분을 쓰고 대조 0줄이지만, 원고 없는 검사(lex·rule·drop)가 같이 돌므로 subqc 를 빼지 않는다.
- 사람 검수 표와 대조(맞는 종류의 도구가 ±1.5초 안 묶음에 있는가, `recall28.py`·`recall24.py`):
  - 12-28-19(독립 검수 23곳): 화면 가림·잘림 10/10(7:46 표 행 가림을 card_small 이 새로 잡음), 말 조각·끝 잘림·유령 단어 4/5, 자막 낱말·브랜드 오기·누락 9/9(`--asr`; 기본 실행 5/9 — 처음 셈 0/9 는 원고 없는 검사가 생기기 전), 내용 0/1. 합 21/23(기본 17/23).
    subqc 는 새 판(lab d07832a)으로 이 편만 CLI 로 다시 돌려 `run/2026-12-28-19/tools` 에 덮고 `--reuse` 로 다시 묶었다. 기본 37후보(drop 30·lex 3·lex_space 2·rule 2), `--asr` 49후보(drop 29·asr_missing 5·lex 4·asr_extra 3·lex_space 2·rule 2·asr 2·card 2). 단독 결과와 대조 빠짐 0·더함 0. 표의 subqc 시간·후보 수는 처음 실행 값.
  - 12-24(업로드 전 검수 22곳, 도구 대상인 것만): 로고 가림 8/8, 말끝 잘림 2/2, 시연 제목 확대 잘림 1/1, 전환·번쩍 6/9(놓친 3곳 중 2곳은 transqc C·B 등급 = info 에만 있음), 라벨-자막 겹침 0/1. 합 17/22.
    처음 셈(9/15)에서 로고 '놓침'은 대조 스크립트가 검수 문서의 '3:08.67~19:06 전 구간' 행을 3:08.67~3:20 으로 잘라 넣은 탓이었다. 그 구간엔 실제 가림이 없고(첫 가림 3:37.7, propsqc_fonts 2차 1절), 검수 문서의 가린 시각 8곳으로 바꿔 다시 셌다.
  - 표본 2편, 판정자는 각 검수 문서 1명. 묶음이 시각만 겹친 다른 종류 후보는 '잡음'으로 세지 않았다.

## 5. 한계
- 도구 결과를 그대로 모으는 것이라 각 도구의 오탐·놓침은 그대로 남는다(3절). 심각도는 도구별 정밀도로 정한 값이지 결함 하나하나의 판정이 아니다.
- 도구 CLI 출력 형식(json 키)이 바뀌면 qcall 정규화(`from_<도구>`)가 깨진다 → 그 도구만 '결과 읽기 실패'로 표시되고 나머지는 나온다. 도구를 고치면 `python tests/test_qcall.py` 와 `--reuse` 로 확인.
- ghostqc 묶음 시각은 단어가 아니라 그 자막 줄 시작이라, 같은 편집점이 아니면 1.5초 묶기로 cutaudit 과 안 묶일 수 있다.
- subqc 띠 OCR 은 원본에 원고 자막이 박혀 있는지 미리 모르므로 늘 돈다(약 6~12분, 캐시 있으면 수 초). 원고 없는 검사도 같은 실행에서 나오므로 `--skip subqc` 는 권하지 않는다.
