"""자율 루프를 가짜 claude 명령으로 검증 (실제 과제 DB는 건드리지 않음). 실행: python tests/test_runner.py"""
import json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))
import lab

tmp = Path(tempfile.mkdtemp())
(tmp / "VERSION").write_text("0.0.0")
lab.LAB, lab.TASKS, lab.STATE, lab.CONF, lab.LOGS, lab.TECH = (tmp, tmp / "tasks.json", tmp / "state", tmp / "config.json",
                                                                 tmp / "logs", tmp / "techniques")
py = sys.executable
fake = tmp / "fake_claude.py"
lab_py = Path(lab.__file__)
# 가짜 세션: 프롬프트에서 과제 ID를 읽어 lab.task-set 으로 상태를 기록하고 JSON 결과를 낸다
fake.write_text(f'''import sys, json, re
sys.path.insert(0, r"{lab_py.parent}")
import lab
from pathlib import Path
t = Path(r"{tmp}")
lab.LAB, lab.TASKS = t, t / "tasks.json"
mode = sys.argv[1]
(t / "argv.txt").write_text(" ".join(sys.argv[3:]), encoding="utf-8")
tid = re.search(r"과제: (T\\d+)", sys.argv[2]).group(1)
if mode == "limit":
    print("Claude usage limit reached. resets at 5pm", file=sys.stderr); sys.exit(1)
(t / "out.md").write_text("x")
lab.task_set(tid, status="done", note="fake 수행", outputs="out.md")
print(json.dumps({{"is_error": False, "result": "done " + tid, "total_cost_usd": 0.01}}))
''', encoding="utf-8")


def conf(mode):
    lab.wj(lab.CONF, {"claude_cmd": [py, str(fake), mode, "{prompt}"], "pause_between_runs_s": 0,
                      "usage_limit_backoff_min": [0], "min_disk_free_gb": 0})


# 1) 정상: 과제 2개를 차례로 끝내고 할 일 없음으로 종료. 담당별 모델·실행 상한이 명령에 붙어야 한다
lab.task_add("A", "g", "d", 1); lab.task_add("B", "g", "d", 2, agent="frame-analyst")
conf("ok"); lab.run_loop(once=True); lab.run_loop(once=True)  # 이제 루프는 과제가 없어도 종료하지 않고 기다리므로 once 로 1개씩
argv = (tmp / "argv.txt").read_text(encoding="utf-8")
assert "--model sonnet" in argv and "--max-budget-usd 5" in argv, argv  # 마지막 실행 = B(frame-analyst → sonnet)
assert [t["status"] for t in lab.tasks()] == ["done", "done"], lab.tasks()
assert not (lab.STATE / "runner.lock").exists()

# 2) 사용량 한도: 과제를 todo로 되돌리고 대기(우회 안 함), --once 면 멈춤
lab.task_add("C", "g", "d", 1)
conf("limit"); lab.run_loop(once=True)
c = next(t for t in lab.tasks() if t["title"] == "C")
assert c["status"] == "todo" and c["attempts"] == 0, c
assert "usage_limit" in (lab.LOGS / "errors.jsonl").read_text(encoding="utf-8")

# 3) CLI 없음: 복구 불가 → PAUSE 신호 남기고 정지
lab.wj(lab.CONF, {"claude_cmd": ["no-such-claude-binary", "{prompt}"], "pause_between_runs_s": 0, "min_disk_free_gb": 0})
lab.run_loop()
assert (lab.STATE / "PAUSE").exists()

# 4) 결과물 없이 done 금지
lab.task_add("D", "g", "d")
try:
    lab.task_set("T0004", status="done"); raise AssertionError("outputs 없이 done 됨")
except SystemExit:
    pass

# 5) 유튜브 차단 6시간 경과 → 표시 지우고 막힌 과제를 todo 로
import os, time
lab.task_add("E", "g", "d"); lab.task_set("T0005", status="blocked", blocked_reason="YouTube 봇 차단 대기")
lab.task_add("F", "g", "d"); lab.task_set("T0006", status="blocked", blocked_reason="사용자 승인 필요")
yb = lab.STATE / "YT_BLOCKED"; yb.write_text("x"); old = time.time() - 7 * 3600; os.utime(yb, (old, old))
assert lab.unblock_youtube() == ["T0005"] and not yb.exists()
st = {t["id"]: t["status"] for t in lab.tasks()}
assert st["T0005"] == "todo" and st["T0006"] == "blocked", st
yb.write_text("x"); assert lab.unblock_youtube() == [] and yb.exists()  # 방금 막힌 건 그대로

# 6) 일 고르게: 같은 우선순위면 최근에 일한 직원이 아닌 사람의 과제를 먼저
for t in lab.tasks():
    if t["status"] in ("todo", "in_progress"): lab.task_set(t["id"], status="dropped")
g = lab.task_add("G", "g", "d", 1, agent="frame-analyst"); lab.task_add("H", "g", "d", 1, agent="qc-inspector")
lab.log("runs.jsonl", {"task": g, "ok": True, "seconds": 1})  # 방금 frame-analyst 가 일함
assert lab.last_agents()[-1] == "frame-analyst", lab.last_agents()
assert lab.next_task()["title"] == "H", lab.next_task()

runs = [json.loads(l) for l in (lab.LOGS / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
print("runner ok:", [(r["task"], r["ok"]) for r in runs], "report:", (lab.LOGS / "daily").exists())
