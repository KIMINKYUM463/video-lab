"""Collect latest videos of 1M+ subscriber (mostly Korean) YouTube channels via yt-dlp.
Usage: python collect.py  -> data/channels.csv, data/videos.csv"""
import csv, json, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor

MIN_SUBS = 1_000_000
N_VIDEOS = 60
EA = ["--extractor-args", "youtube:lang=ko"]  # original Korean titles, not auto-translated
os.makedirs("data", exist_ok=True)

def ytdlp_json(args):
    r = subprocess.run(["yt-dlp", "--flat-playlist", "-J", "--no-warnings", *EA, *args],
                       capture_output=True, timeout=180)
    if r.returncode:
        return None
    return json.loads(r.stdout.decode("utf-8"))

KEYWORDS = ["먹방", "브이로그", "예능", "요리", "게임 실황", "리액션", "경제", "주식", "부동산", "뉴스",
            "케이팝", "뮤직비디오", "댄스 챌린지", "키즈", "동요", "몰래카메라", "웹드라마", "상황극",
            "자동차 리뷰", "IT 리뷰", "언박싱", "메이크업", "패션 하울", "운동 홈트", "다이어트",
            "여행 브이로그", "해외 반응", "역사 이야기", "과학 실험", "공포 썰", "범죄 사건",
            "연애", "커플", "가족 일상", "동물", "강아지", "고양이", "낚시", "캠핑", "애니메이션",
            "롤", "마인크래프트", "배그", "스트리머 하이라이트", "개그", "코미디", "쇼츠 웃긴", "토크쇼",
            "인터뷰", "다큐", "건강 의사", "자기계발", "영어 공부", "영화 리뷰", "드라마 리뷰", "축구", "야구"]

def discover():
    ids = {}
    def one(kw):
        d = ytdlp_json([f"ytsearch40:{kw}"])
        return [(e.get("channel_id"), e.get("channel")) for e in (d or {}).get("entries", []) if e.get("channel_id")]
    with ThreadPoolExecutor(8) as ex:
        for res in ex.map(one, KEYWORDS):
            for cid, name in res:
                ids[cid] = name
    return ids

def fetch(target):
    url = (f"https://www.youtube.com/channel/{target}/videos" if target.startswith("UC")
           else f"https://www.youtube.com/@{target}/videos")
    d = ytdlp_json(["--playlist-items", f"1:{N_VIDEOS}", url])
    if not d or (d.get("channel_follower_count") or 0) < MIN_SUBS:
        return None
    return d

def main():
    targets = [l.strip() for l in open("channels.txt", encoding="utf-8") if l.strip()]
    found = discover()
    print("discovered", len(found), "channels from search", flush=True)
    targets += list(found)
    chans, seen = [], set()
    vids = []
    with ThreadPoolExecutor(10) as ex:
        for d in ex.map(fetch, targets):
            if not d or d.get("channel_id") in seen:
                continue
            seen.add(d["channel_id"])
            chans.append({"channel_id": d["channel_id"], "channel": d.get("channel"),
                          "subs": d["channel_follower_count"]})
            for e in d.get("entries", []):
                if e.get("view_count") is None:
                    continue
                th = (e.get("thumbnails") or [{}])[-1].get("url", "")
                vids.append({"channel_id": d["channel_id"], "channel": d.get("channel"),
                             "subs": d["channel_follower_count"], "video_id": e["id"],
                             "title": e.get("title", ""), "views": e["view_count"],
                             "duration": e.get("duration") or 0, "thumb": th})
            print("ok", d.get("channel"), d["channel_follower_count"], flush=True)
    for name, rows in (("channels", chans), ("videos", vids)):
        with open(f"data/{name}.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(len(chans), "channels,", len(vids), "videos")

if __name__ == "__main__":
    main()
