"""Keep side-track channels whose titles are mostly side-hustle / money interviews.
python side_filter.py -> data/sidei_videos.csv (+ prints channel shares)"""
import csv, re
from collections import defaultdict

CUE = re.compile(r"인터뷰|사장|매출|월\s*\d|버는|벌어|수입|연봉|창업|부업|직업|N잡|n잡|셀러|자영업|퇴사|자수성가|투잡|순수익|억 |만원|월천|부자|장사|가게")
rows = list(csv.DictReader(open("data/side_videos.csv", encoding="utf-8-sig")))
by = defaultdict(list)
for r in rows: by[r["channel_id"]].append(r)
keep = {}
for cid, vs in by.items():
    share = sum(bool(CUE.search(v["title"])) for v in vs) / len(vs)
    if share >= 0.25 and len(vs) >= 30:
        keep[cid] = (vs[0]["channel"], vs[0]["subs"], round(share, 2))
out = [r for r in rows if r["channel_id"] in keep]
with open("data/sidei_videos.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(out)
for cid, (n, s, sh) in sorted(keep.items(), key=lambda x: -int(x[1][1])):
    print(f"{sh:.2f}\t{s}\t{n}")
print(len(keep), "interview channels of", len(by), "|", len(out), "videos")
