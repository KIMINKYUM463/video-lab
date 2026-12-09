# 제목 정성 분류 스펙 (에이전트용)

입력 JSONL의 각 줄({"video_id", "title"})마다 출력 JSONL에 한 줄을 쓴다. 조회수는 주지 않는다(블라인드).

## 필드
- `hook_type` list(1~3개): curiosity_gap(정보 숨김) / number_list(N가지) / how_to / result_proof(결과·성과 제시: "월 3천 번") / confession(고백·폭로) / challenge_experiment(해봤다·도전) / warning_fear(하지 마세요·경고) / comparison(A vs B) / story_narrative(사연·서사) / authority(전문가·현직자) / direct_question / shock_extreme(극단·충격) / insider_secret(아무도 안 알려주는) / transformation(전→후) / identity_callout("30대 직장인이라면") / trend_news / reaction / series_episode / quote_dialogue(대사 인용)
- `emotion` enum: curiosity / fear_anxiety / greed_desire / surprise / humor / anger_injustice / empathy_sadness / admiration / neutral
- `template` string: 제목의 뼈대를 변수로 치환한 공식. 예: "월 3천 버는 27살 쿠팡셀러의 하루" → "[금액] 버는 [나이] [직업]의 [일상]". 구체 명사·숫자는 반드시 [변수]로.
- `subject_persona` string|null: 제목 속 주인공 유형(20대 직장인, 주부, 사장님...)
- `has_specific_number` bool, `money_amount_krw` int|null(제목 속 금액을 원 단위로), `has_age` bool, `has_time_period` bool(3개월 만에, 1년 후)
- `contrast_twist` bool: 의외성/반전 구조("~인데 ~", "~했더니")
- `negation` bool: "안/못/절대/하지마" 포함
- `specificity` 1-5: 1=추상("인생 이야기"), 5=극구체("퇴사 6개월 만에 월 1,200 번 스마트스토어 셀러")
- `clarity` 1-5: 제목만 보고 영상 내용을 알 수 있는 정도
- `curiosity` 1-5: 클릭 안 하면 답을 못 아는 정도
- `promise` string: 시청자가 얻을 것을 10자 이내
- `voice` enum: first_person(내가/저는) / second_person(당신/여러분) / third_person / quote / none
- `ending` enum: noun(명사 종결) / statement(~다/~요) / question / exclaim / ellipsis / quote_close
- `free_offer` bool: 무료로 무언가(자료·강의·템플릿·상담)를 준다는 제안
- `offer_type` enum|null: ebook_pdf / template / prompt / course_lecture / checklist / consulting / tool_site / sample / null
- `value_anchor` bool: 원래 가치·가격 언급("유료로 팔던", "300만원짜리")
- `cta_in_title` bool: 댓글·링크·신청 등 행동 유도
- `front_loaded_hook` bool: 핵심 훅(숫자·충격어·인물)이 앞 10자 안에 있는가

## 출력
각 줄 {"video_id": ..., 필드...}. 다 끝나면 답변에 "N개 완료"와 공식 패턴 관찰 3줄만 적는다.

## 작업 파일 규칙
보조 스크립트나 임시 파일이 필요하면 반드시 C:\Users\a\AppData\Local\Temp\claude\s\287867903898\scratchpad\<입력 파일 이름(확장자 제외)+접두사>\ 폴더 안에만 만든다(예: scratchpad\megaA_vision_018\). 다른 에이전트와 공유되는 폴더에 gen.py 같은 일반 이름을 쓰지 않는다. 출력 파일은 자기 배치 파일 하나만 쓴다.
