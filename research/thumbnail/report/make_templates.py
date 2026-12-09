# Extract top-performing real titles per channel -> skill reference
import pandas as pd, re, sys
FREE = re.compile(r"무료|공짜|드립니다|드려요|드릴게|풀게|풉니다|배포|PDF|템플릿|전자책|자료|양식|공유")
EXCL = re.compile(r"나눔(?!.*(자료|PDF|템플릿))|무료배송")
def top(prefix, rx=None, n=60):
    d = pd.read_csv(f"data/{prefix}_feat.csv").drop_duplicates("video_id")
    d = d[(d.views >= 10000) & (d.duration >= 180)]
    if rx is not None:
        d = d[d.title.str.contains(rx) & ~d.title.str.contains(EXCL)]
    d = d.sort_values("perf", ascending=False).groupby("channel_id").head(2)
    return d.sort_values("perf", ascending=False).head(n)
out = ["# 실제 상위 제목 모음 (채널 중앙값 대비 perf 순, 채널당 최대 2개, 조회수 1만+ 롱폼)\n",
       "perf = 해당 영상 조회수 ÷ 그 채널 롱폼 중앙값. 3.0 = 평소의 3배.\n"]
for name, prefix, rx in [("무료 제공(리드마그넷) 제목", "freeAll", FREE),
                         ("부업 인터뷰/부업 채널 제목", "sidei", None),
                         ("부업 채널(sideA) 제목", "sideA", None)]:
    try: t = top(prefix, rx)
    except FileNotFoundError: continue
    out.append(f"\n## {name} — 상위 {len(t)}\n\n| perf | 조회수 | 채널 | 제목 |\n|---:|---:|---|---|")
    for r in t.itertuples():
        out.append(f"| {r.perf:.1f} | {int(r.views):,} | {r.channel} | {str(r.title).replace('|','/')} |")
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out) + "\n")
print("ok", len(out))
