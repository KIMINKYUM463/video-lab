# 썸네일 정밀 태깅 스펙 (에이전트용)

각 썸네일 이미지를 Read 도구로 직접 열어 보고, 이미지 1장당 JSON 한 줄을 출력 파일(JSONL)에 쓴다.
추측 금지: 보이지 않으면 null. 조회수·성과 정보는 일부러 주지 않는다(편향 방지). 영상 제목은 주어지며 text_role 판단에만 쓴다.

## 공통 규칙
- **채널 템플릿 기본값을 깔고 덮어쓰지 말 것.** 모든 필드는 그 이미지 한 장을 보고 개별 판정한다(외곽선 비율·글자 높이·자간 같은 미세 차이가 분석 대상이다).
- main_face_area_pct: 얼굴이 보이지만 2.5% 미만이면 5로 적는다(0은 얼굴 없음 전용).
- 채널 로고·워터마크·고정 시리즈 배지의 글자는 text_ocr·글자 수·줄 수·덩어리 수·색 수에서 **제외**하고 `logo_text`에 따로 적는다.
- font_family / 색 / 위치는 **가장 큰 주 텍스트** 기준. 두 번째 글꼴은 `font_family_secondary`.
- 크기가 같으면 면적이 더 큰 쪽이 main 색.
- n_people: 합성·반투명·일러스트화된 실제 인물도 1명으로 센다.
- 수치 추정(%, 비율)은 5 단위로 반올림해 적는다.

## 필드 (키 이름 그대로)

### 텍스트 / 타이포그래피
- `has_text` bool
- `text_ocr` string: 썸네일 안의 글자를 줄바꿈은 " / "로 구분해 그대로 옮김
- `n_text_lines` int: 시각적 줄 수
- `n_chars_total` int: 공백 제외 글자 수
- `max_chars_per_line` int
- `n_text_blocks` int: 떨어져 있는 텍스트 덩어리 수
- `text_height_pct` int: 가장 큰 글자 한 줄의 높이 ÷ 이미지 높이 × 100
- `text_area_pct` int: 모든 글자가 차지하는 면적 비율(%) 추정
- `text_position` enum: top / bottom / left / right / center / top-left / top-right / bottom-left / bottom-right / scattered
- `font_family` enum: heavy_gothic(배민도현·Black Han Sans 같은 두꺼운 고딕) / regular_gothic / rounded(둥근 고딕) / handwriting_brush(붓·손글씨) / serif_myeongjo(명조) / pixel_retro / english_display / mixed
- `font_weight` 1-5 (5 = 극굵음)
- `letter_spacing` enum: very_tight(글자끼리 겹치거나 닿음) / tight / normal / wide
- `line_spacing` enum: overlapping / tight / normal / wide / single_line
- `text_outline` enum: none / thin / thick / double(이중 외곽선)
- `outline_px_ratio` int: 외곽선 두께 ÷ 글자 높이 × 100 (대략)
- `text_shadow` enum: none / soft_drop / hard_drop / glow / 3d_extrude
- `text_box` enum: none / solid_box(글자 뒤 단색 박스) / highlight_bar(형광펜 띠) / speech_bubble / gradient_band
- `text_tilt` enum: none / slight / strong
- `text_main_color` string: 주 글자색 이름(white/yellow/red/black/...)
- `text_accent_color` string|null: 강조 단어 색
- `n_text_colors` int
- `emphasis_method` list: size_jump(한 단어만 크게) / color_change / box / underline / circle / none
- `emphasized_word` string|null: 가장 강조된 단어
- `logo_text` string|null
- `font_family_secondary` enum|null (font_family와 같은 값 목록)
- `title_text_overlap` 0-100: 썸네일 글자 중 제목과 겹치는 단어 비율
- `text_role` enum: title_repeat(제목 반복) / complement(제목에 없는 정보 보충) / quote(인물 대사) / number_only / label(채널 로고·시리즈명) / none
- `has_number_in_text` bool, `has_money_in_text` bool, `has_question_mark` bool, `has_exclaim` bool
- `english_in_text` bool

### 인물
- `n_people` int
- `main_face_area_pct` int: 가장 큰 얼굴 면적 비율(%)
- `face_position` enum: left / center / right / none
- `expression` enum: shock_surprise / joy_laugh / anger / sad_cry / serious / disgust / confused / smug / neutral / none
- `expression_intensity` 1-5
- `mouth_open` bool, `eyes_wide` bool, `hand_gesture` bool(손이 얼굴 근처·가리킴 등)
- `gaze` enum: camera / at_object / off_screen / eyes_closed / none
- `person_cutout` bool: 인물이 배경에서 누끼 따져 합성됐는지
- `person_outline_glow` bool: 인물 주변 흰 테두리/발광

### 구성 / 그래픽
- `layout` enum: face_left_text_right / face_right_text_left / face_center_text_top / face_center_text_bottom / text_only / object_center / split_before_after / collage / scene_photo / other
- `n_focal_elements` int: 시선이 가는 주요 요소 개수
- `has_arrow` bool, `has_circle_highlight` bool, `has_red_box` bool, `has_emoji_sticker` bool
- `has_blur_mosaic` bool: 일부러 가린 부분
- `has_logo_or_badge` bool, `has_series_label` bool(EP.3, 1편 등)
- `before_after_compare` bool
- `background_type` enum: real_scene / studio / solid_color / gradient / blurred / screenshot_ui / illustration / dark_vignette
- `object_type` string|null: 사람 외 핵심 사물(음식, 돈, 차, 제품...)
- `has_money_visual` bool(지폐·금괴·통장 등)
- `color_scheme` enum: high_contrast_warm / high_contrast_cool / yellow_black / red_white / monochrome / pastel / dark_moody / natural
- `brightness_feel` 1-5, `clutter` 1-5 (1=매우 단순)
- `style` enum: news_style / variety_tv(예능 자막) / documentary / vlog_natural / mrbeast_style(과장·고채도) / minimal / interview_portrait / gaming / kids_cartoon / music_mv
- `curiosity_gap` 1-5: 썸네일만 보고 "뭐지?" 궁금증이 얼마나 생기는지
- `mobile_legibility` 1-5: 폰 작은 화면에서 글자가 읽히는지
- `one_line_hook` string: 이 썸네일이 던지는 약속을 15자 이내로

### 리드마그넷 / 무료 제공 신호
- `free_word_in_thumb` bool: 무료·공짜·FREE·나눔·드림·공개 같은 단어가 썸네일에 있음
- `offer_object_visible` enum: none / pdf_ebook_cover / document_screenshot / template_ui / gift_box / checklist / course_screen / app_tool_ui / other
- `value_anchor` bool: 가치 표시("30만원 상당", "유료 강의", "1000만원 들여 만든")
- `how_to_get_cue` bool: 받는 방법(댓글, 링크, 설명란, 신청) 표시
- `scarcity_cue` bool: 선착순·마감·오늘만·N명
- `giver_present` bool: 주는 사람이 직접 등장(얼굴)하는지
- `result_proof_visual` bool: 수익 인증·그래프·통장·성과 스크린샷
- `reveal_framing` bool: "전부 공개", "다 알려드림" 같은 공개 프레임

## 출력
각 줄: {"video_id": "...", ...필드}. video_id는 파일 이름 `<id>.jpg`의 `<id>`.
배치 전체가 끝나면 파일에 쓰고, 마지막 답변에는 "N장 완료"와 특이한 관찰 3줄만 적는다.

## 작업 파일 규칙
보조 스크립트나 임시 파일이 필요하면 반드시 C:\Users\a\AppData\Local\Temp\claude\s\287867903898\scratchpad\<입력 파일 이름(확장자 제외)+접두사>\ 폴더 안에만 만든다(예: scratchpad\megaA_vision_018\). 다른 에이전트와 공유되는 폴더에 gen.py 같은 일반 이름을 쓰지 않는다. 출력 파일은 자기 배치 파일 하나만 쓴다.
