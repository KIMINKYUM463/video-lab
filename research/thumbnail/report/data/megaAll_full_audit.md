# 채널 내 비교 전수 검사: megaAll

썸네일 2841장(중복 제거), 채널 245개. 필드 67개의 값마다 '같은 채널에서 이 값이 있는 썸네일 vs 없는 썸네일' 중앙 perf 비교.
검사 271개. 우연히 p<0.05가 나올 기대 개수 ≈ 14개이므로, ☆ 하나만으로는 약하다. ★ 위주로 읽는다.

| 필드 | 값 | n | 이긴 채널/비교 가능 | 승률 | p |
|---|---|---|---|---|---|
| curiosity_gap | 1 | 329 | 20/80 | 25% | 8.6e-06 ★ |
| offer_object_visible | none | 2798 | 25/28 | 89% | 2.7e-05 ★ |
| n_people | 5 | 133 | 55/83 | 66% | 0.004 ★ |
| english_in_text | False | 2159 | 110/181 | 61% | 0.0046 ★ |
| english_in_text | True | 682 | 71/181 | 39% | 0.0046 ★ |
| text_main_color | white | 1104 | 74/187 | 40% | 0.0053 ★ |
| text_main_color | black | 94 | 15/49 | 31% | 0.0094 ★ |
| text_shadow | hard_drop | 361 | 31/86 | 36% | 0.013 ☆ |
| face_position | center | 954 | 82/200 | 41% | 0.013 ☆ |
| line_spacing | wide | 149 | 23/67 | 34% | 0.014 ☆ |
| layout | scene_photo | 612 | 96/160 | 60% | 0.014 ☆ |
| emphasis_method | ["size_jump", "box"] | 37 | 5/22 | 23% | 0.017 ☆ |
| expression | serious | 561 | 101/170 | 59% | 0.017 ☆ |
| layout | face_center_text_bottom | 358 | 53/134 | 40% | 0.019 ☆ |
| style | music_mv | 291 | 36/54 | 67% | 0.02 ☆ |
| background_type | solid_color | 184 | 23/65 | 35% | 0.025 ☆ |
| letter_spacing | tight | 1031 | 97/165 | 59% | 0.029 ☆ |
| font_family | regular_gothic | 296 | 36/94 | 38% | 0.03 ☆ |
| letter_spacing | normal | 1026 | 76/182 | 42% | 0.031 ☆ |
| font_weight | 2 | 137 | 20/57 | 35% | 0.033 ☆ |
| curiosity_gap | 4 | 734 | 104/179 | 58% | 0.036 ☆ |
| style | minimal | 164 | 18/52 | 35% | 0.036 ☆ |
| outline_px_ratio | 4-7 | 532 | 72/121 | 60% | 0.045 ☆ |
| clutter | 2 | 665 | 80/188 | 43% | 0.049 ☆ |
| face_position | right | 685 | 109/190 | 57% | 0.05 ☆ |
| n_people | 1 | 818 | 81/190 | 43% | 0.05 ☆ |
| mobile_legibility | 3 | 186 | 33/85 | 39% | 0.05  |
| reveal_framing | False | 2815 | 6/22 | 27% | 0.052  |
| emphasis_method | ["size_jump"] | 281 | 48/118 | 41% | 0.053  |
| layout | other | 360 | 50/122 | 41% | 0.057  |
| has_blur_mosaic | False | 2721 | 28/73 | 38% | 0.06  |
| has_blur_mosaic | True | 120 | 45/73 | 62% | 0.06  |
| n_text_blocks | 2 | 543 | 73/171 | 43% | 0.066  |
| n_text_lines | 2 | 725 | 73/171 | 43% | 0.066  |
| outline_px_ratio | 8-98 | 503 | 49/119 | 41% | 0.066  |
| clutter | 4 | 824 | 121/215 | 56% | 0.076  |
| n_text_colors | 1 | 680 | 67/157 | 43% | 0.079  |
| style | interview_portrait | 119 | 17/47 | 36% | 0.079  |
| max_chars_per_line | 9-12 | 791 | 83/191 | 43% | 0.082  |
| line_spacing | normal | 354 | 50/120 | 42% | 0.082  |
| style | vlog_natural | 386 | 30/76 | 39% | 0.085  |
| text_position | center | 133 | 26/67 | 39% | 0.086  |
| font_family_secondary | heavy_gothic | 42 | 9/28 | 32% | 0.087  |
| text_main_color | orange | 41 | 9/28 | 32% | 0.087  |
| mobile_legibility | 2 | 80 | 15/42 | 36% | 0.088  |
| text_main_color | red | 227 | 55/93 | 59% | 0.097  |
| n_people | 6 | 77 | 33/53 | 62% | 0.098  |
