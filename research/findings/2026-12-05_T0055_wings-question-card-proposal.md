# T0055 AI윙스 프로그램 질문 카드 누락 · 마지막 flow 시각 버그 — 원본 확인 + 수정안 (승인 대기)

원본은 **읽기만** 했다. 아무 파일도 고치지 않았다.

## 1. 질문 카드 누락 — 원본 v2 에도 있는 회귀 (확인)
| 파일 (읽기만) | `question` 처리 |
|---|---|
| ~/Downloads/윙스인터뷰_스킬 (v1) editor/src/wings/Wings.tsx | 있음: 866행 `qe = events.find(type==='question')`, 배경 흐림(16px·밝기 -45%·확대 4%), 질문 중 자막 숨김, 893행 `<QuestionCard>` (themes.tsx 138행) |
| ~/Downloads/윙스인터뷰_스킬v2 editor/src/wings/Wings.tsx | **없음**: EVENT 표(662행)·ORDER(668행)에 `question` 없음, themes.tsx 파일도 없음. 691행 `C ? <C/> : null` 이 알 수 없는 type 을 **조용히 버림** |
| v2 SKILL.md 34~35행 · project/tools/build_ep.py 3·51행 | "질문 동안 배경 흐림 + 질문 카드(Wings.tsx `question` 이벤트)" 를 전제로 question 이벤트를 만든다 |

→ v2 로 만든 인터뷰형 편은 모두 질문 음성만 나오고 카드는 안 나온다(T0050 에서 7편 A 18.73s 프레임으로 확인, lab-work/W1/C_Aq2.png).

### 수정안 (둘 중 하나를 사용자가 고름)
- **안 A — v1 모양 되살리기**: v1 themes.tsx 의 `QuestionCard` 를 v2 Wings.tsx 로 옮기고(테마 의존 `th` 제거, 색 = v2 의 YEL), v1 866~868·893행 흐림/자막 숨김 로직을 그대로 옮김. 모양은 예전 그대로.
- **안 B — C 버전(VJ-01 종이 카드) 채택**: lab-work/W1/ai-wings-interview-edit/editor/src/wings/Wings.tsx 676~697행 `Question` 컴포넌트(흐린 배경 18px·밝기 .55 + 오프화이트 종이 카드 + Q번호 초록 배지 + 음성 절반 동안 형광펜). 이미 7편 C 렌더에서 나오는 것 확인(T0050). 필요 정의: `paperBg`, `marker`, `GREEN`, `INK`(같은 파일).

v2 Wings.tsx 에 넣을 최소 변경(안 B 기준):
```diff
+// (C 복사본 676~697행 Question, paperBg/marker/GREEN/INK 정의 복사)
 const EVENT = {
   panel: Panel, ..., emoji: Emoji,
+  question: Question,
 };
-const ORDER = ['box', ..., 'subscribe'];
+const ORDER = ['box', ..., 'subscribe', 'question'];  // 맨 위에 그림
```
확인 필요(미검증): 질문 창 동안 대사 자막이 카드 아래로 비치는지 — v1 은 `qe` 가 있으면 자막을 숨겼다. 안 B 를 고르면 v1 878행처럼 `qe ? null : <Subs/>` 도 함께 넣는 것을 권장.
그리고 재발 방지: 691행 `C ? ... : null` 에서 알 수 없는 type 은 `console.warn` 또는 build 단계 assert(EVENT 키 밖 type 이면 실패)로 바꾸기를 권장.

## 2. 마지막 '수익 변화' flow 가 안 나오는 버그 — 원본 프로그램 문제 아님
- `build_ep7.py` 는 **lab-work/W1 에만 있다**(Downloads·Desktop 검색 결과 이 1개). 원본 v2 의 `build_ep.py` 는 flow 의 t1 을 모두 `f(...)`/`M(...)` 편집 시각으로 넣어 같은 문제 없음(92·103·137·239행).
- 버그 위치: lab-work 의 build_ep7.py 120행 `"t1": TOTAL`(원본 시각 199.38 < t0 편집 시각 222.35). 수정: `"t1": M(TOTAL)` 또는 편집 길이(dur). C 변형에서는 이미 `t1=props["dur"]` 로 우회(34~42행).
- 사용자 실제 7편 제작본이 이 스크립트로 만들어졌는지는 **확인 불가**(원본 쪽 7편 build 스크립트 없음). 만들어졌다면 마지막 7초 오른쪽이 비어 있음.

## 승인 요청
1. 질문 카드: 안 A(예전 모양) / 안 B(종이 카드) 중 선택 → 승인 시 v2 원본 Wings.tsx 에 반영 + 1편 재렌더 검수.
2. 미지 type 경고 추가 여부.
