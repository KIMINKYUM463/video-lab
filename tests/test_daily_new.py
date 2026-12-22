"""daily.py 개선(형식별 검색어·층화·가운데 구간·기술 DB 판정) 확인. 네트워크·Claude·Gemini·ffmpeg 안 씀. 실행: python tests/test_daily_new.py"""
import json, re, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))
import daily, lab

# 1) 검색어 파싱: 형식 없으면 '주제'
assert daily.parse_queries("# c\nA b\n인터뷰|x y\n\n") == [("주제", "A b"), ("인터뷰", "x y")]
real_q = daily.parse_queries((Path(daily.__file__).parent / "queries.txt").read_text(encoding="utf-8"))
tags = {t for t, _ in real_q}
assert {"주제", "인터뷰", "interview", "강의", "screen", "다큐", "essay"} <= tags and sum(t != "주제" for t, _ in real_q) >= 10, tags

# 2) 층화: 한 형식·한 채널이 조회수 순으로 독점하지 못함
found = {f"a{i:010d}": (10000 - i, "t", f"ch{i // 6}", "주제") for i in range(30)}  # 주제 30편, 채널당 6편, 조회 높음
found.update({f"b{i:010d}": (100 + i, "t", f"c{i}", "인터뷰") for i in range(10)})
found.update({f"c{i:010d}": (5 + i, "t", f"d{i}", "screen") for i in range(10)})
top_only = sorted(found, key=lambda v: -found[v][0])[:12]
assert all(found[v][3] == "주제" for v in top_only)  # 옛 방식: 12편 전부 주제
got = daily.pick(found, 12)
assert len(got) == len(set(got)) == 12
fmt = lambda v: found[v][3]
assert {fmt(v) for v in got} == {"주제", "인터뷰", "screen"}, [fmt(v) for v in got]
from collections import Counter
assert max(Counter(found[v][2] for v in got).values()) <= 2, Counter(found[v][2] for v in got)
tier_views = [found[v][0] for v in got]
assert min(tier_views) < 100 and max(tier_views) > 9000  # 상·하위 층이 모두 섞임
assert len(daily.pick(found, 100, cap=2)) < 50  # cap 때문에 다 못 채워도 멈춘다(무한루프 없음)
assert len(daily.pick({"x" * 11: (1, "t", "NA", "주제"), "y" * 11: (2, "t", "NA", "주제"), "z" * 11: (3, "t", "NA", "주제")}, 5)) == 3  # 채널 모르면 제한 없음

# 3) 가운데 구간
assert daily.mid_window(300) is None and daily.mid_window(None) is None and daily.mid_window(359) is None
assert daily.mid_window(360) == (120.0, 240.0) and daily.mid_window(1200) == (540.0, 660.0) and daily.mid_window(1365) == (622.0, 742.0)
cmds = []
real_run, daily.subprocess.run = daily.subprocess.run, lambda c, **k: cmds.append(c)
daily.grid("v.mp4", "g.jpg", 540.0)
daily.subprocess.run = real_run
c = cmds[0]
assert c[c.index("-ss") + 1] == "540.0" and c.index("-ss") < c.index("-i") and "t+540.0" in c[c.index("-vf") + 1]
cmds.clear(); daily.subprocess.run = lambda c, **k: cmds.append(c)
daily.grid("v.mp4", "g.jpg", 0)
daily.subprocess.run = real_run
assert "t+0" in cmds[0][cmds[0].index("-vf") + 1]  # 앞 구간도 같은 함수(숫자 = 영상 시각)

# 4) known(): 기술 DB 이름·설명이 목록에 들어가고, 효과 있음 표시, 깨진 파일은 건너뜀
tmp = Path(tempfile.mkdtemp())
daily.LAB = tmp
(tmp / "knowledge/techniques").mkdir(parents=True)
(tmp / "research/findings").mkdir(parents=True); (tmp / "research/daily").mkdir(parents=True)
(tmp / "research/daily/x.md").write_text("### 오래된 기술\n- 본 곳: V1\n", encoding="utf-8")
for i, (n, st) in enumerate([("구역 확대", "구현 완료"), ("주간표 썸네일", "분석 완료")]):
    (tmp / f"knowledge/techniques/DT-{i}.json").write_text(json.dumps({"name": n, "status": st, "observed": "화면 일부를 확대" + "가" * 60}, ensure_ascii=False), encoding="utf-8")
(tmp / "knowledge/techniques/bad.json").write_text("{깨짐", encoding="utf-8")
k = daily.known()
assert "오래된 기술" in k and any(x.startswith("구역 확대(화면 일부를 확대") and x.endswith("[효과 있음]") for x in k), k
assert any(x.startswith("주간표 썸네일(") and "[효과" not in x for x in k) and len(k) == 3, k
assert "{known}" in daily.PROMPT and "[효과 있음]" in daily.PROMPT and "grid_mid.jpg" in daily.PROMPT

# 5) 형식별 집계
text = "### 구역 확대\n- 본 곳: AAAAAAAAAAA, 약 70초 (화면 확인)\n\n기술 없음: BBBBBBBBBBB(이미 아는 기술), CCCCCCCCCCC(새 것 없음)"
t = daily.tally(text, ["AAAAAAAAAAA", "BBBBBBBBBBB", "CCCCCCCCCCC", "DDDDDDDDDDD"],
                {"AAAAAAAAAAA": "screen", "BBBBBBBBBBB": "인터뷰", "CCCCCCCCCCC": "인터뷰"})
assert t == {"screen": [1, 1], "인터뷰": [2, 0], "미확인": [1, 0]}, t
assert daily.format_of("abcdefghijk  제목 (자동 검색, 조회 12, 형식 screen)") == "screen" and daily.format_of("abcdefghijk  제목 (자동 검색, 조회 12)") == "미확인"

# 6) fill_queue 전체 흐름(가짜 yt-dlp): 줄 형식·형식 태그·중복 제외
daily.LAB = tmp; daily.QUEUE = tmp / "queue.txt"; daily.QUERIES = tmp / "queries.txt"
daily.WORK = tmp / "work"; daily.WORK.mkdir(); daily.REFS = tmp / "refs"; daily.REFS.mkdir()
daily.QUERIES.write_text("인터뷰|q1\nscreen|q2\n", encoding="utf-8"); daily.QUEUE.write_text("", encoding="utf-8")
def fake(cmd, **k):
    q = cmd[-1].split(":", 1)[1]
    rows = [f"{q[1]}{i:010d}\t{1000 * (i + 1)}\t600\tch{q}{i % 2}\t제목 {q} {i}" for i in range(6)] + ["short000000\t5\t60\tz\t쇼츠", "dup00000000\t5\t600\tz\t중복"]
    return SimpleNamespace(stdout="\n".join(rows), stderr="", returncode=0)
daily.subprocess.run = fake
(daily.WORK / "dup00000000").mkdir()
out = daily.fill_queue([], add=6)
daily.subprocess.run = real_run
new = [l for l in out if daily.video_id(l)]
assert len(new) == 6 and all("(자동 검색, 조회 " in l and re.search(r"형식 (인터뷰|screen)\)$", l) for l in new), new
assert {daily.format_of(l) for l in new} == {"인터뷰", "screen"} and not any("short" in l or "dup0" in l for l in new)
assert max(Counter(re.search(r"제목 (q\d) \d", l).group(1) + str(int(re.search(r"제목 q\d (\d)", l).group(1)) % 2) for l in new).values()) <= 2  # 같은 채널 2편 이하
assert daily.QUEUE.read_text(encoding="utf-8").count("자동 검색") == 6
print("daily_new ok")
