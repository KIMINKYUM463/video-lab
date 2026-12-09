# 태깅 신뢰도 (독립 2차 태깅 대조)

무작위로 뽑은 썸네일과 무료 영상 제목을 다른 작업자가 원래 태그를 보지 않고 다시 태깅했다. 그 결과를 원래 태그와 비교한다. κ(카파)는 우연히 맞는 비율을 뺀 일치도다. 0.8 이상이면 매우 높음, 0.6~0.8은 높음, 0.4~0.6은 보통, 0.4 미만은 낮음으로 본다. 척도형 필드는 ±1 이내 일치율과 순위상관(spearman)으로 본다.

vision: 90 items double-tagged
| field | type | agree | kappa / within1 | spearman |
|---|---|---|---|---|
| background_type | cat | 83% | κ=0.78 | |
| before_after_compare | cat | 99% | κ=0.90 | |
| brightness_feel | scale | 80% | ±1: 100% | 0.88 |
| clutter | scale | 69% | ±1: 100% | 0.84 |
| color_scheme | cat | 76% | κ=0.70 | |
| curiosity_gap | scale | 74% | ±1: 100% | 0.87 |
| emphasis_method | cat | 74% | κ=0.66 | |
| emphasized_word | cat | 74% | κ=0.74 | |
| english_in_text | cat | 97% | κ=0.93 | |
| expression | cat | 90% | κ=0.87 | |
| expression_intensity | scale | 62% | ±1: 100% | 0.83 |
| eyes_wide | cat | 99% | κ=0.88 | |
| face_position | cat | 92% | κ=0.89 | |
| font_family | cat | 90% | κ=0.76 | |
| font_family_secondary | cat | 77% | κ=0.64 | |
| font_weight | scale | 87% | ±1: 100% | 0.81 |
| free_word_in_thumb | cat | 100% | κ=1.00 | |
| gaze | cat | 94% | κ=0.92 | |
| giver_present | cat | 80% | κ=0.48 | |
| hand_gesture | cat | 96% | κ=0.90 | |
| has_arrow | cat | 99% | κ=0.96 | |
| has_blur_mosaic | cat | 100% | κ=1.00 | |
| has_circle_highlight | cat | 100% | κ=1.00 | |
| has_emoji_sticker | cat | 94% | κ=0.79 | |
| has_exclaim | cat | 100% | κ=1.00 | |
| has_logo_or_badge | cat | 90% | κ=0.79 | |
| has_money_in_text | cat | 99% | κ=0.96 | |
| has_money_visual | cat | 99% | κ=0.92 | |
| has_number_in_text | cat | 98% | κ=0.95 | |
| has_question_mark | cat | 100% | κ=1.00 | |
| has_red_box | cat | 98% | κ=0.79 | |
| has_series_label | cat | 98% | κ=0.86 | |
| has_text | cat | 100% | κ=1.00 | |
| how_to_get_cue | cat | 99% | κ=0.66 | |
| layout | cat | 81% | κ=0.78 | |
| letter_spacing | cat | 79% | κ=0.58 | |
| line_spacing | cat | 79% | κ=0.59 | |
| main_face_area_pct | scale | 91% | ±1: 91% | 0.93 |
| max_chars_per_line | scale | 82% | ±1: 93% | 0.97 |
| mobile_legibility | scale | 80% | ±1: 100% | 0.68 |
| mouth_open | cat | 98% | κ=0.95 | |
| n_chars_total | scale | 69% | ±1: 84% | 0.89 |
| n_focal_elements | scale | 73% | ±1: 99% | 0.78 |
| n_people | scale | 89% | ±1: 96% | 0.95 |
| n_text_blocks | scale | 84% | ±1: 96% | 0.87 |
| n_text_colors | scale | 79% | ±1: 98% | 0.92 |
| n_text_lines | scale | 82% | ±1: 94% | 0.89 |
| object_type | cat | 40% | κ=0.37 | |
| offer_object_visible | cat | 90% | κ=0.77 | |
| one_line_hook | cat | 33% | κ=0.33 | |
| outline_px_ratio | scale | 68% | ±1: 68% | 0.79 |
| person_cutout | cat | 93% | κ=0.84 | |
| person_outline_glow | cat | 98% | κ=0.66 | |
| result_proof_visual | cat | 99% | κ=0.92 | |
| reveal_framing | cat | 98% | κ=0.79 | |
| scarcity_cue | cat | 98% | κ=0.49 | |
| style | cat | 72% | κ=0.67 | |
| text_accent_color | cat | 73% | κ=0.67 | |
| text_area_pct | scale | 40% | ±1: 40% | 0.83 |
| text_box | cat | 78% | κ=0.59 | |
| text_height_pct | scale | 74% | ±1: 74% | 0.75 |
| text_main_color | cat | 87% | κ=0.80 | |
| text_outline | cat | 74% | κ=0.59 | |
| text_position | cat | 87% | κ=0.83 | |
| text_role | cat | 86% | κ=0.73 | |
| text_shadow | cat | 60% | κ=0.38 | |
| text_tilt | cat | 92% | κ=0.50 | |
| title_text_overlap | scale | 29% | ±1: 29% | 0.92 |
| value_anchor | cat | 98% | κ=0.85 | |

title: 100 items double-tagged
| field | type | agree | kappa / within1 | spearman |
|---|---|---|---|---|
| clarity | scale | 76% | ±1: 99% | 0.77 |
| contrast_twist | cat | 94% | κ=0.23 | |
| cta_in_title | cat | 99% | κ=0.85 | |
| curiosity | scale | 71% | ±1: 99% | 0.77 |
| emotion | cat | 77% | κ=0.67 | |
| ending | cat | 87% | κ=0.74 | |
| free_offer | cat | 86% | κ=0.70 | |
| front_loaded_hook | cat | 76% | κ=0.51 | |
| has_age | cat | 100% | κ=1.00 | |
| has_specific_number | cat | 95% | κ=0.89 | |
| has_time_period | cat | 99% | κ=0.95 | |
| hook_type | cat | 48% | κ=0.45 | |
| money_amount_krw | cat | 98% | κ=0.88 | |
| negation | cat | 100% | κ=1.00 | |
| offer_type | cat | 80% | κ=0.74 | |
| specificity | scale | 65% | ±1: 100% | 0.77 |
| subject_persona | cat | 36% | κ=0.24 | |
| value_anchor | cat | 98% | κ=0.89 | |
| voice | cat | 90% | κ=0.65 | |
