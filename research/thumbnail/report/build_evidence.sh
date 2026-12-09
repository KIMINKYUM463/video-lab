# Rebuild skill evidence from deep reports (significant rows only)
out=skill/youtube-hook-formula/references/evidence.md
{
echo "# 근거 데이터 (자동 생성: build_evidence.sh)"
echo
echo "perf = 조회수 ÷ 채널 롱폼 중앙값. 'vs 나머지' = 해당 값 중앙 perf ÷ 나머지 중앙 perf. ★ p<0.01, ☆ p<0.05 (Mann-Whitney). 원본 전체 표: data/*_deep.md"
for p in "freeAll:무료 제공(리드마그넷) 영상" "${SIDE:-sideAll}:부업 채널" "megaAll:100만+ 대형 채널(장르 반전 참고용)"; do
  f=data/${p%%:*}_deep.md; [ -f "$f" ] || continue
  echo; echo "## ${p#*:} — $(sed -n '/^## A/p;/^## B/p' "$f" | tr '\n' ' ')"
  echo; echo "| 항목 | 값 | n | 중앙 perf | vs 나머지 | p |"; echo "|---|---|---|---|---|---|"
  awk '/^###/{h=substr($0,5)} /^## /{h=""} /(★|☆) \|$/{sub(/^\| /,"");print "| " h " | " $0}' "$f"
done
} > "$out"
wc -l "$out"
