# Bundle within-channel audits, pixel typography and combos into the skill (so the skill folder is self-contained)
out=skill/youtube-hook-formula/references/validation.md
{
echo "# 검증 자료 (자동 생성: build_validation.sh)"
echo
echo "같은 채널 안 비교 = 채널마다 '요소 있음 vs 같은 채널의 요소 없음' 중앙 perf를 비교해 이긴 채널 비율을 센 것(부호검정). 50%면 효과 없음."
for p in freeAll:무료 sideAll:부업 megaAll:100만+; do
  k=${p%%:*}; n=${p#*:}
  echo; echo "## $n — 썸네일 주요 요소 (같은 채널 안)"; echo; cat data/${k}_channel_audit.md
  echo; echo "## $n — 제목 요소 (같은 채널 안)"; echo; cat data/${k}_title_audit.md
  echo; echo "## $n — 픽셀 실측 타이포 (타당도 + 같은 채널 안)"; echo
  sed -n '/^- advance/,/^- contrast/p;/^## 1/,/^## 2/p;/^## 3/,$p' data/${k}_typo.md | grep -v "^## 2"
  echo; echo "## $n — 전수 검사 중 p<0.01"; echo; echo "| 필드 | 값 | n | 이긴 채널/비교 가능 | 승률 | p |"; echo "|---|---|---|---|---|---|"
  grep "★" data/${k}_full_audit.md | grep "^| [a-z]"
done
echo; echo "## 채널 분할 검증 (5접기: 학습 채널에서 고른 요소가 처음 보는 채널에서도 맞는가)"
for k in freeAll sideAll megaAll; do echo; tail -n +3 data/${k}_oos.md; done
for k in freeAll sideAll megaAll; do echo; sed "s/^## /## /" data/${k}_title_regex.md; done
echo; echo "## 무료 — 썸네일 × 제목 조합"; echo; tail -n +3 data/freeAll_combo.md
} > "$out"
mkdir -p skill/youtube-hook-formula/scripts && cp typo_measure.py skill/youtube-hook-formula/scripts/
wc -l "$out"
