#!/usr/bin/env bash
# 레퍼런스 받기+측정 (Claude 안 씀). 사용: bash scripts/measure_refs.sh <영상ID> ...   유튜브 차단·디스크 규칙은 automation/daily.py 에 있다
cd "$(dirname "$0")/.." && exec python automation/daily.py measure "$@"
