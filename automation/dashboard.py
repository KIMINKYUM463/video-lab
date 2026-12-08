"""연구소 사무실 화면 (이 PC 전용, 읽기만).

python automation/dashboard.py [--port 8790]  →  http://127.0.0.1:8790
/api 는 tasks.json · state/current.json · logs/runs.jsonl · git log 에서 바로 계산한다 (지어낸 값 없음).
"""
import argparse, datetime as dt, json, re, subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lab

PAGE = Path(__file__).with_name("dashboard.html")


def agents():
    out = {}
    for p in sorted((lab.LAB / ".claude" / "agents").glob("*.md")):
        m = re.search(r"^description:\s*(.+)$", p.read_text(encoding="utf-8"), re.M)
        out[p.stem] = (m.group(1) if m else "")[:90]
    return out


def snapshot():
    ts = lab.tasks()
    cur = lab.rj(lab.STATE / "current.json", {})
    runs = []
    if (lab.LOGS / "runs.jsonl").exists():
        runs = [json.loads(l) for l in (lab.LOGS / "runs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    real = [r for r in runs if r.get("task")]
    today = dt.date.today().isoformat()
    tday = [r for r in real if r["at"].startswith(today)]
    byid = {t["id"]: t for t in ts}
    if cur.get("task") in byid:
        cur = {**cur, "agent": byid[cur["task"]]["agent"], "goal": byid[cur["task"]]["goal"]}
    staff = []
    for name, desc in agents().items():
        mine = sorted([t for t in ts if t["agent"] == name], key=lambda t: t["updated"] or "", reverse=True)
        staff.append({"name": name, "desc": desc, "working": cur.get("agent") == name or any(t["status"] == "in_progress" for t in mine),
                      "done": sum(t["status"] in ("done", "needs_review") for t in mine),
                      "todo": sum(t["status"] in ("todo", "in_progress") for t in mine),
                      "last": [{"id": t["id"], "title": t["title"], "status": t["status"], "progress": t["progress"][:160]}
                               for t in mine[:2]]})
    git = subprocess.run(["git", "log", "-12", "--format=%ad\t%s", "--date=format:%m-%d %H:%M"], cwd=lab.LAB,
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.splitlines()
    yt = lab.STATE / "YT_BLOCKED"
    return {"now": lab.now(), "loop": lab.status()["loop"], "current": cur,
            "tasks": {s: sum(t["status"] == s for t in ts) for s in lab.TASK_STATUS},
            "today": {"runs": len(tday), "minutes": round(sum(r.get("seconds", 0) for r in tday) / 60),
                      "usd": round(sum(r.get("cost_usd") or 0 for r in tday), 2)},
            "total": {"runs": len(real), "usd": round(sum(r.get("cost_usd") or 0 for r in real), 2)},
            "yt_blocked_since": dt.datetime.fromtimestamp(yt.stat().st_mtime).isoformat(timespec="minutes") if yt.exists() else None,
            "disk_free_gb": lab.status()["disk_free_gb"], "staff": staff,
            "recent_runs": [{"at": r["at"][5:16], "task": r["task"], "ok": r["ok"], "min": round(r.get("seconds", 0) / 60, 1),
                             "model": r.get("model"), "title": byid.get(r["task"], {}).get("title", ""),
                             "agent": byid.get(r["task"], {}).get("agent", ""),
                             "status": byid.get(r["task"], {}).get("status", "")} for r in real[-8:]][::-1],
            "commits": [dict(zip(("at", "msg"), l.split("\t", 1))) for l in git]}


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api"):
            body, ctype = json.dumps(snapshot(), ensure_ascii=False).encode(), "application/json; charset=utf-8"
        elif self.path in ("/", "/index.html"):
            body, ctype = PAGE.read_bytes(), "text/html; charset=utf-8"
        else:
            self.send_error(404); return
        self.send_response(200)
        self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8790)
    a = ap.parse_args()
    print(f"연구소 사무실: http://127.0.0.1:{a.port}")
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()  # 127.0.0.1 = 이 PC 에서만 접속 가능
