"""VEK-07 synthetic evidence harness. No real executor, no network, no child process."""
import argparse
import hashlib
import json
import os
import platform
import re
import sys
import time
import traceback
from collections import Counter
from pathlib import Path
from threading import Event
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from orchestrator.task_queue import Queue
from orchestrator.scheduler import Scheduler, WATCHDOG_SECONDS


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(queue):
    with queue.tx() as conn:
        return [dict(row) for row in conn.execute(
            "SELECT id,payload,state,attempts,max_attempts,token,expires FROM tasks ORDER BY id"
        )]


def terminal(rows):
    return all(r["state"] in ("DONE", "FAILED") and r["token"] is None
               and r["expires"] is None for r in rows)


class TraceQueue:
    """Observe the original Queue; neither replace its claim nor fake clocks."""
    def __init__(self, queue, events, started, on_claim=None, on_transition=None):
        self.queue = queue
        self.events = events
        self.started = started
        self.on_claim = on_claim
        self.on_transition = on_transition

    def claim(self, lease_seconds=180):
        task = self.queue.claim(lease_seconds)
        if task is not None:
            self.events.append({"kind": "claim", "id": task["id"],
                                "attempt": task["attempts"],
                                "elapsed_s": time.monotonic() - self.started})
            if self.on_claim:
                self.on_claim(task)
        return task

    def recover(self):
        count = self.queue.recover()
        self.events.append({"kind": "recover", "count": count,
                            "elapsed_s": time.monotonic() - self.started})
        return count

    def transition(self, task_id, token, target):
        result = self.queue.transition(task_id, token, target)
        self.events.append({"kind": "transition", "id": task_id, "target": target,
                            "ok": result, "elapsed_s": time.monotonic() - self.started})
        require(result, "unexpected scheduler transition rejection")
        if self.on_transition:
            self.on_transition(task_id, target)
        return result


def workload(path, evidence):
    started = time.monotonic()
    q = Queue(path)
    expected = {f"pilot-{i:03d}": "mock:fail" if i % 5 == 0 else "mock:pass"
                for i in range(1, 101)}
    for task_id, payload in expected.items():
        q.enqueue(task_id, payload)
    events = evidence["events"] = []
    s = Scheduler(TraceQueue(q, events, started))
    for _ in range(100):
        require(s.step(), "queue drained before 100 tasks")
    require(not s.step(), "unexpected extra claim")
    rows = snapshot(Queue(path))
    evidence.update(rows=rows, counts=dict(Counter(r["state"] for r in rows)),
                    elapsed_s=time.monotonic() - started)
    claims = [e for e in events if e["kind"] == "claim"]
    transitions = [e for e in events if e["kind"] == "transition"]
    require(len(rows) == 100 and {r["id"] for r in rows} == set(expected), "lost/extra IDs")
    require(evidence["counts"] == {"DONE": 80, "FAILED": 20}, "wrong terminal counts")
    require(terminal(rows), "nonterminal task or active lease")
    require(all(r["attempts"] == 1 and r["payload"] == expected[r["id"]]
                and r["state"] == ("DONE" if r["payload"] == "mock:pass" else "FAILED")
                for r in rows), "wrong attempt/payload/outcome")
    require(Counter(e["id"] for e in claims) == Counter(expected.keys())
            and all(e["attempt"] == 1 for e in claims), "duplicate/missing claims")
    require(len(transitions) == 200 and all(e["ok"] for e in transitions),
            "missing/failed transitions")
    for task_id, payload in expected.items():
        require([e["target"] for e in transitions if e["id"] == task_id]
                == ["VERIFYING", "DONE" if payload == "mock:pass" else "FAILED"],
                "unexpected transition order")
    evidence["status"] = "PASS"


def stale_checks(queue, old, target):
    return {"renew_rejected": not queue.renew(old["id"], old["token"]),
            "transition_rejected": not queue.transition(old["id"], old["token"], target)}


def recovery(path, evidence):
    started = time.monotonic()
    q = Queue(path)
    old = {}
    for task_id, state in (("interrupt-running", "RUNNING"),
                           ("interrupt-verifying", "VERIFYING")):
        q.enqueue(task_id, "mock:pass", max_attempts=2)
        task = q.claim(lease_seconds=3)
        require(task is not None and task["id"] == task_id, "fixture claim mismatch")
        if state == "VERIFYING":
            require(q.transition(task_id, task["token"], "VERIFYING"), "fixture transition")
        old[task_id] = task
    # Abandon the two leases; Queue closes each SQLite transaction. No worker is live.
    q = Queue(path)
    before = {r["id"]: r for r in snapshot(q)}
    require(before["interrupt-running"]["state"] == "RUNNING"
            and before["interrupt-verifying"]["state"] == "VERIFYING"
            and all(r["attempts"] == 1 for r in before.values()), "interruption not durable")
    evidence["interrupted_states"] = {k: v["state"] for k, v in before.items()}
    wait_started = time.monotonic()
    deadline = wait_started + 15
    expires = max(t["expires"] for t in old.values())
    while time.time() < expires and time.monotonic() < deadline:
        time.sleep(0.05)
    require(time.time() >= expires, "lease expiry not observed")
    evidence["expiry_wait_s"] = time.monotonic() - wait_started
    stale = evidence["stale"] = {}
    for task_id, task in old.items():
        target = "VERIFYING" if task_id.endswith("running") else "DONE"
        stale[task_id] = {"expired": stale_checks(q, task, target)}
        require(all(stale[task_id]["expired"].values()), "expired token accepted")
    evidence["recovered_count"] = q.recover()
    require(evidence["recovered_count"] == 2, "wrong recovery count")
    pending = snapshot(Queue(path))
    require(len(pending) == 2 and all(r["state"] == "PENDING" and r["attempts"] == 1
            and r["token"] is None and r["expires"] is None for r in pending),
            "recovered pending state not durable")

    def on_claim(task):
        prior = old[task["id"]]
        checks = stale_checks(q, prior, "VERIFYING")
        checks["new_token_distinct"] = task["token"] != prior["token"]
        stale[task["id"]]["reclaimed"] = checks
        require(all(checks.values()) and task["attempts"] == 2, "stale fencing/retry failure")

    def on_transition(task_id, target):
        if target == "VERIFYING":
            checks = stale_checks(q, old[task_id], "DONE")
            checks["still_verifying"] = q.get(task_id)["state"] == "VERIFYING"
            stale[task_id]["new_verifying"] = checks
            require(all(checks.values()), "stale DONE fencing failure")

    events = evidence["events"] = []
    s = Scheduler(TraceQueue(Queue(path), events, started, on_claim, on_transition))
    require(s.step() and s.step() and not s.step(), "recovery drain mismatch")
    rows = snapshot(Queue(path))
    evidence.update(rows=rows, elapsed_s=time.monotonic() - started)
    require(len(rows) == 2 and terminal(rows)
            and all(r["state"] == "DONE" and r["attempts"] == 2
                    and r["max_attempts"] == 2 for r in rows), "restart outcome mismatch")
    require(all("reclaimed" in v and "new_verifying" in v for v in stale.values()), "missing reclaimed fencing evidence")
    evidence["status"] = "PASS"


class ObservedIdleStop:
    """Stop after two REAL idle waits and the subsequent scheduler tick."""
    def __init__(self, queue, evidence, started):
        self.queue = queue
        self.evidence = evidence
        self.started = started
        self.event = Event()
        self.waits = evidence["waits"] = []
        self.old = None

    def is_set(self):
        return self.event.is_set()

    def wait(self, seconds):
        if len(self.waits) == 2:
            self.event.set()
            return True
        require(0 < seconds <= WATCHDOG_SECONDS, "invalid idle wait")
        start = time.monotonic()
        if len(self.waits) == 1:
            # Inject an abandoned synthetic lease only AFTER the second idle wait begins.
            self.queue.enqueue("watchdog-abandoned", "mock:pass", max_attempts=2)
            self.old = self.queue.claim(lease_seconds=1)
            require(self.old is not None, "watchdog fixture claim failed")
            self.evidence["injected_elapsed_s"] = time.monotonic() - self.started
        remaining = max(0, seconds - (time.monotonic() - start))
        interrupted = self.event.wait(remaining)
        self.waits.append({"requested_s": seconds, "elapsed_s": time.monotonic() - start,
                           "start_elapsed_s": start - self.started, "interrupted": interrupted})
        require(not interrupted, "idle wait interrupted")
        return interrupted


def watchdog(path, evidence):
    started = time.monotonic()
    q = Queue(path)
    events = evidence["events"] = []
    stop = ObservedIdleStop(q, evidence, started)

    def on_claim(task):
        require(stop.old is not None and task["id"] == stop.old["id"], "wrong watchdog claim")
        checks = stale_checks(q, stop.old, "VERIFYING")
        checks["new_token_distinct"] = task["token"] != stop.old["token"]
        evidence["stale"] = checks
        require(all(checks.values()) and task["attempts"] == 2, "watchdog fencing failure")

    scheduler = Scheduler(TraceQueue(q, events, started, on_claim))
    evidence["configured_interval_s"] = scheduler.interval
    require(WATCHDOG_SECONDS == scheduler.interval == 180, "watchdog default changed")
    scheduler.run(stop)
    rows = snapshot(Queue(path))
    recoveries = [e for e in events if e["kind"] == "recover"]
    evidence.update(rows=rows, elapsed_s=time.monotonic() - started,
                    observed_tick_intervals_s=[b["elapsed_s"] - a["elapsed_s"]
                                              for a, b in zip(recoveries, recoveries[1:])],
                    clean_stop=stop.is_set())
    require(stop.is_set() and len(stop.waits) == 2, "missing clean stop/two waits")
    require([e["count"] for e in recoveries] == [0, 0, 1],
            "recovery did not occur on next eligible tick")
    # Allow small observation/scheduling jitter. A slow host must be reviewed, not silently passed.
    require(all(175 <= w["requested_s"] <= 180 and w["elapsed_s"] >= w["requested_s"] - 0.1
                for w in stop.waits), "idle durations not observed")
    require(all(179.9 <= d <= 195 for d in evidence["observed_tick_intervals_s"]),
            "180-second watchdog timing outside pilot observation window")
    require(recoveries[-1]["elapsed_s"] > evidence["injected_elapsed_s"], "wrong recovery order")
    require(len(rows) == 1 and terminal(rows) and rows[0]["state"] == "DONE"
            and rows[0]["attempts"] == 2, "watchdog durable outcome mismatch")
    evidence["status"] = "PASS"


def forbidden(*args, **kwargs):
    raise RuntimeError("unexpected network/process API invocation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-sha", required=True, help="HEAD verified externally by operator")
    parser.add_argument("--output", required=True, type=Path, help="new directory outside checkout")
    args = parser.parse_args()
    require(re.fullmatch(r"[0-9a-f]{40}", args.candidate_sha), "expected full candidate SHA")
    output = args.output.resolve()
    require(output != ROOT and ROOT not in output.parents, "output must be outside checkout")
    output.mkdir(exist_ok=False)
    started = time.monotonic()
    report = {"schema": "vek07-mock-pilot-v1", "status": "HOLD",
              "candidate_sha_declared": args.candidate_sha,
              "sha_verification": "operator verifies git HEAD before/after; harness does not run git",
              "os": platform.system(), "os_release": platform.release(),
              "python": platform.python_version(),
              "command_template": "python -B scripts/vek07_mock_pilot.py --candidate-sha SHA --output NEW_DIRECTORY",
              "mode": "mock-only", "phases": {}, "errors": [],
              "guard_scope": "Python socket/subprocess/os.system tripwires only; not OS containment"}
    exit_code = 1
    try:
        report["source_sha256"] = {name: sha256(ROOT / name) for name in (
            "scripts/vek07_mock_pilot.py", "orchestrator/task_queue.py",
            "orchestrator/scheduler.py", "adapters/codex.py")}
        with patch("socket.socket", side_effect=forbidden), \
             patch("socket.create_connection", side_effect=forbidden), \
             patch("socket.getaddrinfo", side_effect=forbidden), \
             patch("subprocess.Popen", side_effect=forbidden), \
             patch("os.system", side_effect=forbidden):
            for name, run in (("workload", workload), ("recovery", recovery), ("watchdog", watchdog)):
                phase = report["phases"][name] = {"status": "HOLD"}
                print("START", name, flush=True)
                run(output / (name + ".sqlite3"), phase)
                print("PASS", name, flush=True)
        report["status"] = "PASS"
        exit_code = 0
    except BaseException as exc:
        # Keep partial synthetic evidence, but do not expose absolute traceback paths.
        report["errors"].append({"type": type(exc).__name__, "message": str(exc).replace(str(ROOT), "<checkout>").replace(str(output), "<output>"),
                                 "frames": [{"file": Path(f.filename).name, "line": f.lineno,
                                             "function": f.name} for f in traceback.extract_tb(exc.__traceback__)]})
    finally:
        report["elapsed_s"] = time.monotonic() - started
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        summary = {"status": report["status"], "candidate_sha_declared": args.candidate_sha,
                   "phase_status": {k: v["status"] for k, v in report["phases"].items()},
                   "counts": report["phases"].get("workload", {}).get("counts", {}),
                   "elapsed_s": report["elapsed_s"], "errors": report["errors"]}
        (output / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        files = sorted(p for p in output.iterdir() if p.is_file())
        (output / "SHA256SUMS").write_text("".join(f"{sha256(p)}  {p.name}\n" for p in files), encoding="utf-8")
        print(json.dumps(summary, indent=2, sort_keys=True), flush=True)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
