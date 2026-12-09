# 채널 내 비교 전수 검사: sideAll

썸네일 2125장(중복 제거), 채널 133개. 필드 67개의 값마다 '같은 채널에서 이 값이 있는 썸네일 vs 없는 썸네일' 중앙 perf 비교.
검사 240개. 우연히 p<0.05가 나올 기대 개수 ≈ 12개이므로, ☆ 하나만으로는 약하다. ★ 위주로 읽는다.

| 필드 | 값 | n | 이긴 채널/비교 가능 | 승률 | p |
|---|---|---|---|---|---|
| has_money_in_text | False | 1351 | 39/120 | 32% | 0.00016 ★ |
| has_money_in_text | True | 774 | 81/120 | 68% | 0.00016 ★ |
| has_logo_or_badge | False | 1339 | 28/91 | 31% | 0.00031 ★ |
| has_logo_or_badge | True | 786 | 63/91 | 69% | 0.00031 ★ |
| text_role | title_repeat | 789 | 80/122 | 66% | 0.00074 ★ |
| has_number_in_text | False | 804 | 41/117 | 35% | 0.0016 ★ |
| has_number_in_text | True | 1321 | 76/117 | 65% | 0.0016 ★ |
| gaze | at_object | 272 | 60/90 | 67% | 0.0021 ★ |
| brightness_feel | 4 | 723 | 76/118 | 64% | 0.0022 ★ |
| n_chars_total | 8-12 | 100 | 14/47 | 30% | 0.0079 ★ |
| background_type | illustration | 127 | 14/46 | 30% | 0.011 ☆ |
| reveal_framing | False | 1976 | 25/72 | 35% | 0.013 ☆ |
| reveal_framing | True | 149 | 47/72 | 65% | 0.013 ☆ |
| line_spacing | tight | 1674 | 56/88 | 64% | 0.014 ☆ |
| line_spacing | normal | 300 | 28/78 | 36% | 0.017 ☆ |
| outline_px_ratio | 8-98 | 501 | 50/78 | 64% | 0.017 ☆ |
| text_outline | thick | 707 | 55/87 | 63% | 0.018 ☆ |
| mobile_legibility | 4 | 524 | 40/104 | 38% | 0.024 ☆ |
| text_role | complement | 1201 | 49/124 | 40% | 0.024 ☆ |
| color_scheme | dark_moody | 300 | 34/90 | 38% | 0.026 ☆ |
| brightness_feel | 1 | 32 | 5/21 | 24% | 0.027 ☆ |
| english_in_text | False | 1748 | 66/109 | 61% | 0.035 ☆ |
| english_in_text | True | 377 | 43/109 | 39% | 0.035 ☆ |
| expression | neutral | 432 | 68/113 | 60% | 0.038 ☆ |
| outline_px_ratio | 0-0 | 901 | 37/95 | 39% | 0.04 ☆ |
| text_outline | none | 901 | 37/95 | 39% | 0.04 ☆ |
| title_text_overlap | 61-100 | 510 | 68/114 | 60% | 0.049 ☆ |
| text_box | gradient_band | 292 | 18/51 | 35% | 0.049 ☆ |
| curiosity_gap | 1 | 75 | 4/17 | 24% | 0.049 ☆ |
| person_cutout | False | 1529 | 52/85 | 61% | 0.05  |
| person_cutout | True | 596 | 33/85 | 39% | 0.05  |
| offer_object_visible | app_tool_ui | 85 | 26/39 | 67% | 0.053  |
| clutter | 4 | 601 | 75/128 | 59% | 0.063  |
| gaze | camera | 745 | 53/128 | 41% | 0.063  |
| text_position | bottom-right | 43 | 5/19 | 26% | 0.064  |
| expression | serious | 504 | 48/116 | 41% | 0.077  |
| curiosity_gap | 4 | 849 | 72/124 | 58% | 0.088  |
| text_shadow | hard_drop | 330 | 42/69 | 61% | 0.091  |
| font_family | heavy_gothic | 1714 | 48/80 | 60% | 0.093  |
| emphasis_method | ["size_jump", "color_change"] | 305 | 54/91 | 59% | 0.093  |
