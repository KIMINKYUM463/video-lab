# 채널 내 비교 전수 검사: freeAll

썸네일 3725장(중복 제거), 채널 410개. 필드 67개의 값마다 '같은 채널에서 이 값이 있는 썸네일 vs 없는 썸네일' 중앙 perf 비교.
검사 286개. 우연히 p<0.05가 나올 기대 개수 ≈ 14개이므로, ☆ 하나만으로는 약하다. ★ 위주로 읽는다.

| 필드 | 값 | n | 이긴 채널/비교 가능 | 승률 | p |
|---|---|---|---|---|---|
| curiosity_gap | 1 | 444 | 25/83 | 30% | 0.00038 ★ |
| offer_object_visible | app_tool_ui | 471 | 77/116 | 66% | 0.00053 ★ |
| clutter | 1 | 220 | 22/68 | 32% | 0.0049 ★ |
| background_type | illustration | 621 | 42/114 | 37% | 0.0064 ★ |
| style | news_style | 517 | 87/141 | 62% | 0.0068 ★ |
| font_family_secondary | rounded | 92 | 37/54 | 69% | 0.0091 ★ |
| expression_intensity | 5 | 43 | 23/31 | 74% | 0.011 ☆ |
| has_series_label | False | 3164 | 80/130 | 62% | 0.011 ☆ |
| has_series_label | True | 561 | 50/130 | 38% | 0.011 ☆ |
| reveal_framing | False | 3287 | 68/170 | 40% | 0.011 ☆ |
| reveal_framing | True | 438 | 102/170 | 60% | 0.011 ☆ |
| text_accent_color | yellow | 783 | 129/220 | 59% | 0.012 ☆ |
| offer_object_visible | pdf_ebook_cover | 159 | 9/33 | 27% | 0.014 ☆ |
| text_main_color | red | 183 | 48/74 | 65% | 0.014 ☆ |
| letter_spacing | normal | 1352 | 107/252 | 42% | 0.02 ☆ |
| text_tilt | slight | 431 | 87/145 | 60% | 0.02 ☆ |
| text_tilt | none | 3245 | 64/158 | 41% | 0.021 ☆ |
| n_text_blocks | 6 | 48 | 27/39 | 69% | 0.024 ☆ |
| n_text_lines | 7 | 94 | 43/67 | 64% | 0.027 ☆ |
| emphasis_method | ["size_jump", "color_change"] | 492 | 108/185 | 58% | 0.027 ☆ |
| layout | face_center_text_top | 42 | 19/26 | 73% | 0.029 ☆ |
| color_scheme | dark_moody | 486 | 66/160 | 41% | 0.032 ☆ |
| has_number_in_text | False | 1575 | 121/278 | 44% | 0.036 ☆ |
| has_number_in_text | True | 2150 | 157/278 | 56% | 0.036 ☆ |
| has_question_mark | False | 3029 | 96/224 | 43% | 0.038 ☆ |
| has_question_mark | True | 696 | 128/224 | 57% | 0.038 ☆ |
| line_spacing | single_line | 263 | 69/116 | 59% | 0.051  |
| text_area_pct | 1-9 | 130 | 6/22 | 27% | 0.052  |
| background_type | studio | 193 | 48/78 | 62% | 0.054  |
| emphasis_method | ["color_change", "box"] | 295 | 65/109 | 60% | 0.055  |
| background_type | screenshot_ui | 416 | 78/133 | 59% | 0.056  |
| n_text_blocks | 4 | 296 | 78/133 | 59% | 0.056  |
| text_accent_color | red | 423 | 89/154 | 58% | 0.063  |
| how_to_get_cue | False | 3649 | 33/52 | 63% | 0.07  |
| how_to_get_cue | True | 76 | 19/52 | 37% | 0.07  |
| style | minimal | 920 | 65/153 | 42% | 0.075  |
| n_text_colors | 5 | 85 | 31/49 | 63% | 0.085  |
| text_outline | double | 131 | 31/49 | 63% | 0.085  |
| has_exclaim | False | 2664 | 103/233 | 44% | 0.088  |
| has_exclaim | True | 1061 | 130/233 | 56% | 0.088  |
| mobile_legibility | 2 | 81 | 12/35 | 34% | 0.09  |
| color_scheme | monochrome | 137 | 32/51 | 63% | 0.092  |
| n_text_blocks | 2 | 1296 | 118/264 | 45% | 0.096  |
| result_proof_visual | False | 3516 | 38/93 | 41% | 0.097  |
| result_proof_visual | True | 209 | 55/93 | 59% | 0.097  |
