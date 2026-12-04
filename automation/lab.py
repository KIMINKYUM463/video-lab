"""lab — 연구 관리 프로그램 (CLI).

python automation/lab.py status                 현재 상태·수치 (모두 파일에서 계산)
python automation/lab.py tasks                  과제 목록 → TASKS.md 재생성
python automation/lab.py task-add "제목" --goal "..." --done-when "..." [--priority 1-5] [--agent X]
python automation/lab.py task-set T0001 status=done note="..." outputs=a.md,b.json
python automation/lab.py tech-check             knowledge/techniques/*.json 형식·상태 검증
python automation/lab.py env                    이 PC 실행 환경 검사 → workers/<PC>.json
python automation/lab.py report                 오늘 연구 보고서 → logs/daily/YYYY-MM-DD.md
python automation/lab.py next                   다음에 할 과제 (실행 중 2번째 과제 고를 때)
python automation/lab.py run [--once]           자율 연구 루프 (claude -p 로 과제 하나씩 실행)
python automation/lab.py pause|resume|stop      루프 제어 (파일 신호, 실행 중 과제는 끝까지 감)
"""
import argparse, datetime as dt, json, os, platform, shutil, socket, subprocess, sys, time
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
TASKS = LAB / "automation" / "tasks.json"
STATE = LAB / "automation" / "state"
CONF = LAB / "automation" / "config.json"
LOGS = LAB / "logs"
TECH = LAB / "knowledge" / "techniques"
now = lambda: dt.datetime.now().isoformat(timespec="seconds")

TASK_STATUS = ["todo", "in_progress", "blocked", "needs_review", "done", "dropped"]
TECH_STATUS = ["연구 대상", "분석 대기", "분석 진행 중", "분석 완료", "구현 대기", "구현 진행 중", "구현 완료", "테스트 중",
               "검수 대기", "검수 실패", "개선 필요", "검수 완료", "안정 버전 반영", "실제 영상 적용", "성과 검증"]
TECH_REQUIRED = ["id", "name", "category", "status", "version", "analyzed_at", "agent", "references", "observed", "measured",
                 "estimated", "unknown", "purpose", "apply_when", "avoid_when", "genres", "implementation", "tests", "qc", "history"]
# 증거 없이 올라갈 수 없는 상태 → 필요한 필드
TECH_GATES = {"구현 완료": ["implementation.code"], "검수 완료": ["implementation.code", "tests", "qc.report"],
              "안정 버전 반영": ["implementation.code", "tests", "qc.report", "stable_version"]}


def rj(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def wj(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)  # 원자적 교체: 중간에 꺼져도 파일이 깨지지 않음


def log(name, rec):
    LOGS.mkdir(exist_ok=True)
    with open(LOGS / name, "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": now(), **rec}, ensure_ascii=False) + "\n")


# ---------- tasks ----------
def tasks():
    return rj(TASKS, [])


def task_add(title, goal, done_when, priority=3, agent="", related=""):
    ts = tasks()
    tid = f"T{len(ts) + 1:04d}"
    ts.append({"id": tid, "title": title, "goal": goal, "done_when": done_when, "priority": priority, "agent": agent,
               "related": related, "status": "todo", "created": now(), "started": None, "updated": now(),
               "attempts": 0, "progress": "", "done_steps": [], "outputs": [], "blocked_reason": "", "next": ""})
    wj(TASKS, ts)
    render_tasks()
    return tid


def task_set(tid, **kv):
    ts = tasks()
    t = next((t for t in ts if t["id"] == tid), None)
    if not t:
        sys.exit(f"과제 없음: {tid}")
    for k, v in kv.items():
        if k == "status" and v not in TASK_STATUS:
            sys.exit(f"status는 {TASK_STATUS} 중 하나")
        if k == "status" and v == "done" and not (t["outputs"] or kv.get("outputs")):
            sys.exit("done 처리하려면 outputs(결과물 경로)가 있어야 한다")
        if k in ("outputs", "done_steps"):
            v = t[k] + [x for x in (v.split(",") if isinstance(v, str) else v) if x and x not in t[k]]
        if k == "note":
            k, v = "progress", v
        t[k] = v
    if kv.get("status") == "in_progress" and not t["started"]:
        t["started"] = now()
    t["updated"] = now()
    for o in t["outputs"]:
        if not (LAB / o).exists() and not Path(o).exists():
            print(f"경고: 결과물 경로가 없음 → {o}")
    wj(TASKS, ts)
    render_tasks()


def render_tasks():
    ts = tasks()
    order = {s: i for i, s in enumerate(TASK_STATUS)}
    lines = ["# TASKS", "", "> 자동 생성 파일 (`python automation/lab.py tasks`). 직접 고치지 말고 `task-add`/`task-set`을 쓴다.", "",
             "| ID | P | 상태 | 과제 | 담당 | 진행 | 다음 |", "|---|---|---|---|---|---|---|"]
    for t in sorted(ts, key=lambda t: (order[t["status"]], t["priority"], t["id"])):
        lines.append(f'| {t["id"]} | {t["priority"]} | {t["status"]} | {t["title"]} | {t["agent"]} | '
                     f'{t["progress"][:80]} | {("막힘: " + t["blocked_reason"]) if t["status"] == "blocked" else t["next"][:60]} |')
    (LAB / "TASKS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def last_agents(n=2):
    """최근 실행 n번의 담당 직원 (같은 직원에게 일이 몰리지 않게)"""
    if not (LOGS / "runs.jsonl").exists():
        return []
    byid = {t["id"]: t["agent"] for t in tasks()}
    runs = [json.loads(l) for l in (LOGS / "runs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    return [byid.get(r["task"], "") for r in runs if r.get("task")][-n:]


def next_task():
    order = {"in_progress": 0, "todo": 1}
    c = [t for t in tasks() if t["status"] in order and t["attempts"] < 3]
    c = sorted(c, key=lambda t: (order[t["status"]], t["priority"], t["id"]))
    if not c:
        return None
    if c[0]["status"] == "in_progress":
        return c[0]  # 하던 일은 마저 한다
    # 같은 우선순위 안에서는 최근 2번 일한 직원이 아닌 사람의 과제를 먼저 (사용자: 다른 직원도 일해야 함)
    recent = set(last_agents())
    same = [t for t in c if t["priority"] == c[0]["priority"]]
    return next((t for t in same if t["agent"] not in recent), c[0])


# ---------- techniques ----------
def tech_check(quiet=False):
    errs, count = [], {}
    for p in sorted(TECH.glob("*.json")):
        try:
            t = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            errs.append(f"{p.name}: JSON 오류 {e}")
            continue
        miss = [k for k in TECH_REQUIRED if k not in t]
        if miss:
            errs.append(f"{p.name}: 필드 없음 {miss}")
        if t.get("status") not in TECH_STATUS:
            errs.append(f"{p.name}: 잘못된 status {t.get('status')}")
        for need in TECH_GATES.get(t.get("status"), []):
            cur = t
            for part in need.split("."):
                cur = cur.get(part) if isinstance(cur, dict) else None
            if not cur:
                errs.append(f"{p.name}: '{t.get('status')}' 상태인데 증거 '{need}' 비어 있음")
        count[t.get("status")] = count.get(t.get("status"), 0) + 1
    if not quiet:
        print("\n".join(errs) or "기술 DB 형식 OK")
    return errs, count


# ---------- env ----------
def env_check():
    def ver(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.splitlines()[0][:80]
        except Exception:
            return None
    mods = {}
    for m in ["numpy", "cv2", "scipy", "faster_whisper", "PIL", "psutil"]:
        try:
            __import__(m)
            mods[m] = True
        except Exception:
            mods[m] = False
    try:
        import ctranslate2
        cuda = ctranslate2.get_cuda_device_count()
    except Exception:
        cuda = 0
    du = shutil.disk_usage(LAB)
    info = {"worker": socket.gethostname(), "checked": now(), "os": platform.platform(), "python": sys.version.split()[0],
            "ffmpeg": ver(["ffmpeg", "-version"]), "node": ver(["node", "--version"]), "git": ver(["git", "--version"]),
            "claude_cli": ver(["claude", "--version"]), "cuda_devices": cuda, "python_modules": mods,
            "disk_free_gb": round(du.free / 1e9, 1), "engine_version": (LAB / "VERSION").read_text().strip()}
    try:
        import psutil
        info["ram_gb"] = round(psutil.virtual_memory().total / 1e9, 1)
        info["cpu_count"] = psutil.cpu_count()
    except Exception:
        pass
    wj(LAB / "workers" / f"{info['worker']}.json", info)
    bad = [k for k, v in {"ffmpeg": info["ffmpeg"], "git": info["git"], **mods}.items() if not v]
    info["missing"] = bad
    return info


# ---------- status / report ----------
def status():
    ts = tasks()
    errs, tc = tech_check(quiet=True)
    runs = [json.loads(l) for l in (LOGS / "runs.jsonl").read_text(encoding="utf-8").splitlines()] if (LOGS / "runs.jsonl").exists() else []
    analyzed = [p.name for p in (LAB / "research" / "references").glob("*.md")]
    cur = rj(STATE / "current.json", {})
    st = {"engine_version": (LAB / "VERSION").read_text().strip(),
          "loop": "stopped" if (STATE / "STOP").exists() else "paused" if (STATE / "PAUSE").exists() else ("running" if cur else "idle"),
          "current": cur, "tasks": {s: sum(t["status"] == s for t in ts) for s in TASK_STATUS},
          "techniques": tc, "technique_db_errors": len(errs), "reference_analyses": len(analyzed),
          "runs": len(runs), "run_minutes_total": round(sum(r.get("seconds", 0) for r in runs) / 60, 1),
          "run_errors": sum(not r.get("ok") for r in runs),
          "disk_free_gb": round(shutil.disk_usage(LAB).free / 1e9, 1)}
    return st


def report():
    day = dt.date.today().isoformat()
    runs = [json.loads(l) for l in (LOGS / "runs.jsonl").read_text(encoding="utf-8").splitlines()] if (LOGS / "runs.jsonl").exists() else []
    runs = [r for r in runs if r["at"].startswith(day)]
    upd = [t for t in tasks() if (t["updated"] or "").startswith(day)]
    st = status()
    lines = [f"# 일일 연구 보고서 {day}", "", "모든 수치는 tasks.json / logs/runs.jsonl / knowledge 파일에서 계산했다.", "",
             f"- 엔진 버전: {st['engine_version']}", f"- 자율 실행: {len(runs)}회, 실패 {sum(not r.get('ok') for r in runs)}회, "
             f"{round(sum(r.get('seconds', 0) for r in runs) / 60, 1)}분",
             f"- 과제 상태: {st['tasks']}", f"- 기술 DB: {st['techniques']} (형식 오류 {st['technique_db_errors']})", "",
             "## 오늘 갱신된 과제", ""]
    lines += [f"- {t['id']} [{t['status']}] {t['title']} — {t['progress']}" for t in upd] or ["- 없음"]
    lines += ["", "## 실행 로그", ""] + [f"- {r['at']} {r.get('task')} ok={r.get('ok')} {r.get('note', '')[:120]}" for r in runs]
    p = LOGS / "daily" / f"{day}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


# ---------- autonomous loop ----------
DEFAULT_CONF = {
    # 프롬프트는 표준 입력으로 넘긴다: Windows npm 설치본은 claude.cmd 라 여러 줄 인자가 cmd.exe 에서 깨진다
    "claude_cmd": ["claude", "-p", "--output-format", "json", "--permission-mode", "acceptEdits",
                   "--allowedTools", "Read,Write,Edit,Glob,Grep,Bash,PowerShell,Agent,WebSearch,WebFetch"],
    # 토큰 절약 (사용자 승인 2026-12-04, 실측: 실행마다 고정 약 5.7만 토큰, Sonnet 은 Opus 의 약 절반)
    # 단순 작업(다운로드·측정 실행·기록·배포) → sonnet, 판단·분석·검수·구현 → opus. 과제에 "model" 필드가 있으면 그것이 우선.
    "default_model": "opus",
    "model_by_agent": {"reference-researcher": "sonnet", "frame-analyst": "sonnet", "knowledge-keeper": "sonnet", "release-manager": "sonnet"},
    "max_budget_usd": 5,     # 실행 1회 상한 (평소 약 2.7) — 비정상적으로 길어지는 실행 차단
    "tasks_per_run": 2,      # 고정비를 나누려고 한 실행에서 과제 최대 2개
    "run_timeout_min": 150, "max_runs_per_day": 30, "min_disk_free_gb": 15, "pause_between_runs_s": 60,
    "usage_limit_backoff_min": [30, 60, 120, 300], "max_same_error": 3,
    "usage_limit_markers": ["usage limit", "rate limit", "429", "overloaded", "limit reached", "resets at"],
}

PROMPT = """너는 lab/ 의 자율 연구 세션이다. 먼저 CLAUDE.md, PROGRESS.md, TASKS.md 를 읽어라.
이번 실행에서 할 과제: {tid} — {title}
목적: {goal}
완료 조건: {done_when}
지금까지 진행: {progress}
다음 할 일(기록): {next}

규칙: CLAUDE.md 의 연구 원칙을 지킨다. 계획 설명만 하지 말고 실제로 실행·측정·구현·검증한다.
이 실행에서 할 수 있는 만큼 진행한 뒤 반드시 아래 명령으로 상태를 기록하고 끝낸다:
  python automation/lab.py task-set {tid} status=<in_progress|needs_review|blocked|done> note="실제로 한 일" next="다음 할 일" outputs=<만든 파일들,쉼표>
  (blocked 면 blocked_reason="..." 도 적는다. 사용자 승인이 필요한 일은 하지 말고 blocked 로 남긴다.)
PROGRESS.md 의 '최근 기록'에 한 줄 추가한다. 새로 필요한 과제가 보이면 task-add 로 등록한다.
마지막으로 GitHub 에 정리한다: git add -A → git commit -m "<과제ID> <한 일 요약>" (메시지 끝 줄: Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>) → git push.
영상·PNG 같은 대용량 파일과 API 키는 커밋하지 않는다(.gitignore 확인). push 가 실패하면 PROGRESS.md 에 적고 넘어간다.
이 PC는 Windows 다: 명령은 PowerShell 도구로 실행하고(python, git 사용 가능), 서브에이전트에게도 그렇게 지시한다.
.claude/ 폴더(에이전트 설정) 수정은 자율 세션에서 막혀 있다 — 필요하면 과제로 남겨 대화 세션에 맡긴다.
토큰 절약: 이 과제를 기록(task-set)한 뒤 여유가 있으면 `python automation/lab.py next` 가 알려 주는 다음 과제를
같은 실행에서 하나 더 진행한다 (이번 실행 최대 {tasks_per_run}개, 같은 방식으로 in_progress → 기록 → 커밋).
Gemini(analyze/gemini_video.py)는 필요한 구간만(--start/--end), 낮은 fps 로 쓰고, 글자만 읽을 때는 --model gemini-flash-lite-latest.
"""


def unblock_youtube(hours=6):
    """유튜브 봇 차단 표시가 6시간 지났으면 지우고, 그 때문에 막힌 과제를 todo 로 되돌린다."""
    f = STATE / "YT_BLOCKED"
    if not f.exists() or time.time() - f.stat().st_mtime < hours * 3600:
        return []
    f.unlink(missing_ok=True)
    back = [t["id"] for t in tasks() if t["status"] == "blocked"
            and any(k in (t["blocked_reason"] or "") for k in ("YouTube", "봇", "YT_BLOCKED"))]
    for tid in back:
        task_set(tid, status="todo", blocked_reason="", next="유튜브 차단 풀림 — 다운로드 재시도 (한 번에 최대 3편)")
    if back:
        log("runs.jsonl", {"task": None, "ok": True, "note": f"youtube unblock → {back}"})
    return back


def run_loop(once=False):
    conf = {**DEFAULT_CONF, **rj(CONF, {})}
    STATE.mkdir(parents=True, exist_ok=True)
    lock = STATE / "runner.lock"
    if lock.exists():
        pid = lock.read_text().strip()
        try:
            import psutil
            alive = psutil.pid_exists(int(pid))
        except Exception:
            alive = True
        if alive:
            sys.exit(f"이미 실행 중 (pid {pid}). 중복 실행 방지.")
    lock.write_text(str(os.getpid()))
    (STATE / "STOP").unlink(missing_ok=True)
    if os.name == "nt" and not once:
        # 이 프로세스가 살아 있는 동안만 Windows 자동 절전 방지 (ES_CONTINUOUS|ES_SYSTEM_REQUIRED). 전원 설정은 바꾸지 않는다.
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    backoff_i, same_err, last_err = 0, 0, None

    def wait(sec):  # 쉬는 동안에도 STOP 을 1분마다 확인
        end = time.time() + sec
        while time.time() < end and not (STATE / "STOP").exists():
            time.sleep(min(60, max(1, end - time.time())))

    try:
        while True:
            conf = {**DEFAULT_CONF, **rj(CONF, {})}  # 매 회 다시 읽음: 설정 바꿔도 재시작 불필요
            if (STATE / "STOP").exists():
                print("STOP 신호 → 종료"); break
            if (STATE / "PAUSE").exists():
                time.sleep(30); continue
            unblock_youtube()
            day = dt.date.today().isoformat()
            today = [l for l in (LOGS / "runs.jsonl").read_text(encoding="utf-8").splitlines()
                     if day in l[:20] and '"task": null' not in l] if (LOGS / "runs.jsonl").exists() else []
            if len(today) >= conf["max_runs_per_day"]:
                if once: break
                # 종료하지 않고 다음 날까지 기다렸다가 이어서 한다 (사용자: 쉬지 말 것, 하지만 하루 한도는 지킴)
                tomorrow = dt.datetime.combine(dt.date.today() + dt.timedelta(days=1), dt.time(0, 5))
                print(f"오늘 실행 한도 {conf['max_runs_per_day']}회 도달 → {tomorrow} 까지 대기")
                wait((tomorrow - dt.datetime.now()).total_seconds()); continue
            if shutil.disk_usage(LAB).free / 1e9 < conf["min_disk_free_gb"]:
                print("저장 공간 부족 → 종료"); log("errors.jsonl", {"error": "disk_low"}); break
            t = next_task()
            if not t:
                if once: break
                print("지금 할 수 있는 과제 없음(막힘 등) → 20분 뒤 다시 확인"); wait(20 * 60); continue
            task_set(t["id"], status="in_progress")
            wj(STATE / "current.json", {"task": t["id"], "title": t["title"], "since": now(), "pid": os.getpid()})
            prompt = PROMPT.format(tid=t["id"], title=t["title"], goal=t["goal"], done_when=t["done_when"],
                                   progress=t["progress"] or "없음", next=t["next"] or "없음",
                                   tasks_per_run=conf["tasks_per_run"])
            as_arg = any("{prompt}" in c for c in conf["claude_cmd"])
            cmd = [c.replace("{prompt}", prompt) for c in conf["claude_cmd"]]
            model = t.get("model") or conf["model_by_agent"].get(t["agent"], conf["default_model"])
            cmd += ["--model", model, "--max-budget-usd", str(conf["max_budget_usd"])]
            cmd[0] = shutil.which(cmd[0]) or cmd[0]  # Windows: claude → claude.CMD 경로 (subprocess는 .cmd를 스스로 못 찾음)
            t0 = time.time()
            try:
                r = subprocess.run(cmd, cwd=LAB, input=None if as_arg else prompt, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=conf["run_timeout_min"] * 60)
                out, code = r.stdout + r.stderr, r.returncode
            except subprocess.TimeoutExpired:
                out, code = "timeout", -1
            except FileNotFoundError:
                out, code = "claude CLI 없음", -2
            secs = round(time.time() - t0)
            (STATE / "current.json").unlink(missing_ok=True)
            low = out.lower()
            is_limit = any(m in low for m in conf["usage_limit_markers"]) and code != 0
            try:
                res = json.loads(r.stdout) if code == 0 else {}
            except Exception:
                res = {}
            ok = code == 0 and not res.get("is_error", False)
            log("runs.jsonl", {"task": t["id"], "ok": ok, "code": code, "seconds": secs, "cost_usd": res.get("total_cost_usd"), "model": model,
                               "note": (res.get("result") or out)[-400:]})
            after = next(x for x in tasks() if x["id"] == t["id"])
            if ok and after["updated"] <= dt.datetime.fromtimestamp(t0).isoformat(timespec="seconds"):
                task_set(t["id"], attempts=after["attempts"] + 1, progress=after["progress"] + " [runner: 세션이 상태를 기록하지 않음]")
            if is_limit:
                wait_m = conf["usage_limit_backoff_min"][min(backoff_i, len(conf["usage_limit_backoff_min"]) - 1)]
                backoff_i += 1
                task_set(t["id"], status="todo")
                log("errors.jsonl", {"error": "usage_limit", "wait_min": wait_m})
                print(f"사용량 한도 → {wait_m}분 대기 (우회 시도 안 함)")
                if once: break
                wait(wait_m * 60); continue
            backoff_i = 0
            if not ok:
                sig = out[-200:]
                same_err = same_err + 1 if sig == last_err else 1
                last_err = sig
                task_set(t["id"], status="todo", attempts=after["attempts"] + 1)
                log("errors.jsonl", {"error": "run_failed", "task": t["id"], "code": code, "tail": sig})
                if code == -2 or same_err >= conf["max_same_error"]:
                    print("같은 오류 반복/복구 불가 → 일시 정지"); (STATE / "PAUSE").write_text(sig); break
            if once:
                break
            time.sleep(conf["pause_between_runs_s"])
    finally:
        lock.unlink(missing_ok=True)
        (STATE / "current.json").unlink(missing_ok=True)
        report()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--goal", default="")
    ap.add_argument("--done-when", default="")
    ap.add_argument("--priority", type=int, default=3)
    ap.add_argument("--agent", default="")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    c = a.cmd
    if c == "status":
        print(json.dumps(status(), ensure_ascii=False, indent=1))
    elif c == "tasks":
        render_tasks(); print((LAB / "TASKS.md").read_text(encoding="utf-8"))
    elif c == "task-add":
        print(task_add(a.args[0], a.goal, a.done_when, a.priority, a.agent))
    elif c == "task-set":
        kv = dict(x.split("=", 1) for x in a.args[1:])
        if "priority" in kv: kv["priority"] = int(kv["priority"])
        if "attempts" in kv: kv["attempts"] = int(kv["attempts"])
        task_set(a.args[0], **kv)
    elif c == "tech-check":
        sys.exit(1 if tech_check()[0] else 0)
    elif c == "env":
        print(json.dumps(env_check(), ensure_ascii=False, indent=1))
    elif c == "next":
        t = next_task()
        print(json.dumps({k: t[k] for k in ("id", "title", "goal", "done_when", "progress", "next", "agent")}, ensure_ascii=False, indent=1) if t else "남은 과제 없음")
    elif c == "report":
        print(report())
    elif c == "run":
        run_loop(a.once)
    elif c in ("pause", "stop"):
        STATE.mkdir(parents=True, exist_ok=True); (STATE / c.upper()).write_text(now()); print(f"{c} 신호 기록")
    elif c == "resume":
        (STATE / "PAUSE").unlink(missing_ok=True); (STATE / "STOP").unlink(missing_ok=True); print("재개 가능 (run 다시 실행)")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
