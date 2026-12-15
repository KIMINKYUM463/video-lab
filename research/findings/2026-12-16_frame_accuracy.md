> 이 문서는: (1) frames_decoded != frames_expected 인 측정을 전부 찾아 영향 범위를 적고, (2) 인터뷰 영상에서 실사 컷과 그래픽 교체를 기존 값(diff, area, kind, luma)만으로 얼마나 구분하는지 정답 180개로 잰 결과다 (T0046, T0041).

## 1. frames_decoded vs frames_expected (T0046)
방법: ../lab-work 의 frames.json 411개 summary 비교 + 원본이 남은 44개는 `ffprobe -count_packets` 로 실제 패킷 수와 대조(`D:\video-lab-work\night1216\frame-analyst\vfr_check.py`).

| 항목 | 결과 |
|---|---|
| 불일치 영상 | **1개**: ZH9R0-CP0Ms (decoded 45192, expected 78930, 차 -33738 = 43% 빠짐; AV1, 29.97fps, 2633.7s). 나머지 410개는 일치 |
| ZH9R0 원인 | 밀림이 아니라 **디코딩 중단**: frame_diff.csv 마지막 행 t=1507.9s. 원본 mp4 는 지금 없음(refs/ 에 info.json 만) → 재측정 불가 |
| ZH9R0 영향 | 앞 1508s 안의 프레임 번호는 문제없음(추정). 그러나 hard_change 444개·scene 48·shot_len(mean 5.9s, p90 6.0s: 마지막 칸이 1125s 로 잡힘)은 전체 영상을 대표하지 않음. 이 영상 근거 문서: knowledge/techniques/RC-21.json, research/findings/2026-12-09_rc17-25_check.md(30초·75초 = 범위 안, 영향 작음), 2026-12-09_hook_structure.md·proof_footage.md(앞부분 기준이면 영향 작음, 전체 비율이면 큼 → 확인 필요) |
| 원본 있는 44개 | 전부 ffprobe 패킷 수 = frames_decoded (밀림 0). T1·A_original 은 vlab 를 현재 코드로 다시 돌려 컷 프레임 1041/1041, 89/89 완전 일치 |
| 수정 전(2026-12-04 15:30 커밋 a48d918 이전) 측정 51개 | 원본 남은 26개 중 밀림 확인된 것 없음. 원본 없는 25개(0rFb0zlLW4E, 38X2aKcDbjk, 5TF8BKFWERo 등 YouTube 레퍼런스 22개 + 윙스_1204m/1205m/1206m)는 재측정 불가. **영향 작음 판단**: YouTube 다운로드는 대부분 CFR 이고 VFR 이었던 건 T1 한 개뿐이며 그것은 이미 확인됨(추정) |

중요한 한계: **frames_decoded == frames_expected 는 밀림 검출 기준이 못 된다.** expected 가 duration*fps 이고 수정 전 vlab 는 cfr 로 복제해 그 수를 채웠기 때문이다. 밀림은 ffprobe 패킷 수(원본 필요)로만 확인된다. T1 의 avg_frame_rate(1382540000/23066043) != r_frame_rate(60000/1001) 가 VFR 신호이므로 `avg != r` 도 검사 후보.
제안(적용 안 함): `D:\video-lab-work\night1216\frame-analyst\vlab_decode_check.diff` — 디코딩 중단 시 경고.

## 2. 실사 컷 vs 그래픽 교체 (T0041)
정의: 컷 직전·직후 프레임 쌍을 눈으로 보고 **r = 앞뒤 모두 카메라 영상**, **g = 앞이나 뒤가 스크린캡처·슬라이드·자료 이미지·타이틀 카드**.
표본: 영상 9편 x 상위 diff 컷 20개 = 180 (시트 PNG 를 눈으로 확인). 개발 5편(oqnDkP1FEg8, B0a5ak9dxaU, FfWQMdOH5LY, itObCxPovPY, 2qyODiQ3evc) 100개, 시험 4편(5iV7NuZBBoA, 5ZGsrbQbcbE, mtt8jIsIdQg, WuwjjEfkJ4Y) 80개. 정답 표와 코드: research/scripts/cut_vs_graphic_1216.py.

| 규칙 (개발 5편에서 고른 단일 문턱: diff >= 85.75 이면 g) | 표본 | g 정밀도 | g 재현율 | 정확도 | "전부 r" 기준선 |
|---|---|---|---|---|---|
| 개발 | 100 (r75, g25) | 0.77 (20/26) | 0.80 (20/25) | 0.89 | 0.75 |
| 시험 | 80 (r48, g32) | 0.82 (28/34) | 0.875 (28/32) | 0.875 | 0.60 |
| kind==scene 으로 g 판정 (시험) | 80 | 1.00 (8/8) | 0.25 (8/32) | - | - |

해석: diff 가 크면 그래픽일 확률이 높다(g 중앙값 92.8 vs r 69.8). 그러나 **표본이 diff 상위 20개뿐이라 모두 56~124 구간**이고, 문턱은 이 좁은 구간 안에서 고른 것이다. 전체 컷(대부분 diff 가 작은 자막 교체·움직임)에는 그대로 적용할 수 없다. area, luma 변화, 앞뒤 프레임 diff 는 단독으로는 r/g 를 못 나눈다(두 분포가 거의 겹침). kind=scene 은 오탐이 없지만 g 의 25~28% 만 잡는다 → "scene 이면 그래픽"은 쓸 수 있으나 "scene 아님 = 실사"는 틀린다. 영상별로 편중이 크다(g 는 2qyODiQ3evc·WuwjjEfkJ4Y 에 각 20개) → 영상 단위 일반화는 약함.
확인한 것: 위 180개 라벨(눈). 추정: 전체 컷으로의 일반화, 문턱 85.75.

## 3. 도구 문제 발견: 컷 시트가 1프레임 어긋남 (과제 등록 대상)
`vlab frames --sheets` 가 문서대로 "왼쪽 3번째 칸 = 컷 프레임"이 아니다. 9편 180개 시트에서 칸 사이 변화가 최대인 위치를 재면 **114개(63%)가 한 칸 앞(2번째 칸)**에서 컷이 나온다. 영상별: oqn·itOb 100% 정상, B0a 14/20, 5iV7 16/20, 5ZGs 18/20, mtt8 18/20 어긋남; 같은 영상 안에서도 프레임 번호가 커질수록 어긋나는 구간이 생김(B0a: 322~4481 정상, 11258 이후 전부 어긋남) → 시간 탐색(`-ss frame/fps`)과 passthrough 프레임 번호가 어긋나는 VFR/타임스탬프 편차. 영향: 시트로 컷 앞뒤를 눈으로 비교하면 "컷 아님"처럼 보인다(내가 처음에 거짓 컷 50개로 잘못 라벨했던 원인). 재현: `python research/scripts/cut_vs_graphic_1216.py` 마지막 줄 또는 B0a5ak9dxaU/sheets/cut_011717.png. 개선 제안(engine-developer): contact_sheet 를 `-ss` 대신 `select=between(n\,a\,b)` 프레임 번호 선택으로.

## 한계
정답은 한 사람(나)이 눈으로 단 것이라 교차 검증이 없다. 조회수와의 관계는 다루지 않았다.
