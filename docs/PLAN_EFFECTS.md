# 화면 효과 자동 배치 제안 (scripts/plan_effects.py)

> 이 문서는: 효과 자동 배치 도구(scripts/plan_effects.py) 사용법과 규칙(카드 밀도·간격·효과음 크기). 영상에 효과를 자동으로 배치할 때 본다.

편집 Claude 가 v0.5.0 효과(docs/EFFECTS.md)를 **어느 영상이든 같은 기준으로** 넣도록, 자막·단어 시각만 보고 events 를 제안한다. 렌더·Whisper 를 쓰지 않아 몇 초면 끝난다.

```powershell
python scripts/plan_effects.py <build 구간 props.json> --words <words.json> --offset <props시각-words시각> --questions 질문지.txt -o plan.json
```
- `plan.json` 의 `events` = 확신 높은 것만 (그대로 build events 에 붙여 넣을 수 있음). `auto[].fill` 에 적힌 빈 칸(title·role 등)은 편집 Claude 가 채운다.
- `review` = 판단이 필요한 후보와 빠진 이유(확신 낮음 / 겹침 / 밀도 초과 / 이름 카드와 동시). 편집 Claude 가 화면을 보고 고르거나 버린다.
- 후킹 구간은 `--hook` (가장 큰 금액 하나로 거대 글씨, 범퍼 없음).

## 규칙 (tests/test_plan_effects.py 가 확인)
- 화면 글은 자막 원문을 **잘라 쓰기만** 한다. 숫자·금액은 말한 글자 그대로(새 숫자 없음).
- 체크·행·단계 시각 = 그 말이 **처음** 나온 단어 시각(words 있으면 실측, 없으면 글자 수 비례 추정).
- `--audio <구간 소리> [--audio-offset 소리시각-props시각]` (+ `--words`): 말에 맞춰 켜지는 시각(항목·단계·표 줄·비교 승자·거대 글씨)을 실제 말 시작으로 옮긴다. STT 는 쉼 앞의 앞말 꼬리(0.1~0.45초)와 무음을 뒤 단어에 붙여 단어 시작을 0.3~0.7초 이르게 적는다("벌었다가 / 월" 224.93 → 실제 225.42). 쉼이 단어 끝에서 끝나거나 앞소리가 길면 그 단어를 말하고 쉰 것이라 옮기지 않는다(`TAIL_RULE`). 단어 시작이 아닌 손으로 맞춘 시각도 그대로 둔다. BGM 없는 목소리 파일을 주는 것이 정확하다.
- 체크리스트는 다음 카메라 컷 1프레임 전에 끝난다. 다른 패널은 컷을 넘어도 되지만 다음 질문(자막 빈 구간) 전에 끝난다.
- 패널(체크리스트·칩·단계 바·표·비교·카드 쌓기)은 같은 시간에 하나, 1분에 3개까지. 로고는 이름 카드와 동시에 안 넣는다.
- 만들지 않는 것: 종이 캔버스·화면 형광펜(이미지·좌표 필요), 진행자 자막 색(출연자가 말하지 않는 화면인지 눈으로 봐야 함), 로고(사용 권한 확인 필요 → 항상 review).
- 카드 간격(T0073): `short_gaps`·`fix_gaps` — 맞닿은 카드(간격 0)도 위반으로 잰다. 사람만 1.5초 확보: 앞 카드 끝 당기기 → 안쪽 시각 없는 카드는 다음 질문 카드 뒤로 → 덜 값진 카드 뺌. 질문 카드는 고정. 규칙 presets/density.json `gap_fix`.
- 효과음 크기(T0073): `crest_db`·`sfx_gain(level, crest)` — 가정 9dB 대신 파일의 실제 crest(step 4.2, panel 11.8)로 환산해 강조음을 목소리 대비 -8~-12 dB 에 둔다. 규칙 presets/sfx_rules.json `gain`(k=3.0 은 QC 2점 보정). 실측 53개(길이·peak·RMS·crest) = presets/sfx_library.json (효과음 원본 폴더 `editor/sfx`, 상대 경로 키).

## 효과음 정리 `--fix-sfx` (2026-12-16)
build 가 만든 `audio.json` 의 효과음을 믹스(mix.py) 전에 정리한다. 구간 폴더(props.json·audio.json)를 **영상 순서대로** 준다. 원본은 그대로 두고 `-o` 폴더에 같은 형식의 audio.json 을 쓴다. 고친 이유는 화면에 한 줄씩 나온다.

```powershell
python scripts/plan_effects.py work/build/hook work/build/intro work/build/outro --fix-sfx --sfx-dir ../editor/sfx -o work/build_sfx
```
- **늦게 들리는 소리 당김**: 서서히 커지는 소리는 파일 시작보다 늦게 들린다(에너지 5% 지점: panel 245ms, chapter 226, gift 644, money 3). 들리는 시작이 붙은 화면 효과보다 120ms 넘게 늦으면 화면 시각에 맞춘다. 구간 첫 효과는 t 가 음수가 될 수 있다(앞 구간 끝에서 미리 시작, mix.py 가 그대로 받는다). 영상 맨 앞보다 앞으로는 안 간다.
- **너무 큰 소리 줄임**: `gain.emphasis_level_db` 의 위쪽(-8dB)을 넘는 v 만 `sfx_gain` 으로 낮춘다. 작은 소리를 키우지는 않는다.
- **빼기**(sfx_rules.json `priority` 낮은 것부터): 다른 소리와 0.9초 안, 같은 소리 10초 안 반복, 10초에 3개 넘음, 1분 상한(`max_per_min`, 컷 휙 제외) 넘음. 질문 카드·캔버스의 같은 소리와 한 카드 안 항목 소리는 반복을 허용한다.
- 옛 이름(whoosh_big 등)은 mix.py `ALIAS` 와 같은 표(`SFX_ALIAS`)로 실제 나가는 파일을 잰다. mix.py 표를 바꾸면 같이 바꾼다.
- 파일이 없는 소리는 시각·크기를 그대로 두고 알린다. 근거·전후 수치: research/findings/2026-12-16_sfx_placement.md

## 7편 서론 시험 (lab-work/W1/plan_effects_7.json, 2026-12-09)
사람·에이전트가 고른 D 버전 events 중 이 도구가 다루는 17개: **자동 일치 14**, review 에 있음 2(단계 바·카드 쌓기), 놓침 1(글자 숫자 없는 비교 '조회수 vs 구매'). D 에 없는 자동 제안은 0.
주의: 이 도구는 같은 7편으로 규칙을 맞췄다 → 다른 편에서는 일치율이 더 낮을 수 있다. 질문 글은 D 의 질문 카드 글을 질문지로 썼다(시각 일치만 의미 있음).
