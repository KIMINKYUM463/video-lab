#!/usr/bin/env bash
# 레퍼런스 일괄 측정: 다운로드(≤1080p) → vlab all → subs → 원본 영상 삭제(측정 결과·info.json 은 남김)
# 사용: bash scripts/measure_refs.sh <영상ID> [<영상ID> ...]
cd "$(dirname "$0")/.."
REFS=../lab-work/refs; mkdir -p "$REFS"
for id in "$@"; do
  free=$(python -c "import shutil;print(int(shutil.disk_usage('.').free/1e9))")
  if [ "$free" -lt 15 ]; then echo "STOP 디스크 여유 ${free}GB < 15GB"; exit 1; fi
  if [ -f "../lab-work/$id/subs.json" ]; then echo "SKIP $id (이미 측정)"; continue; fi
  yt-dlp -q --no-progress -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]" --merge-output-format mp4 \
    --write-info-json -o "$REFS/%(id)s.%(ext)s" "https://www.youtube.com/watch?v=$id" 2>&1 | grep -v "JavaScript runtime" | tail -2
  [ -f "$REFS/$id.mp4" ] || { echo "FAIL download $id"; continue; }
  python analyze/vlab.py all "$REFS/$id.mp4" --sheets 20 2>&1 | grep -v -i warn | tail -1
  python analyze/subs.py "$REFS/$id.mp4" > /dev/null && echo "OK subs $id"
  rm -f "$REFS/$id.mp4" && echo "DONE $id (원본 삭제, 측정 결과 보존)"
done
