"""Separate disposable synthetic pilot. The accepted mock Scheduler is untouched."""
from pathlib import Path
import tempfile
from adapters.local_model import LocalModelAdapter, PILOT_MODE, MAX_INPUT_BYTES
from orchestrator.task_queue import Queue

MAX_TASKS = 16


def run_local_pilot(payloads, adapter=None, *, mode="disabled"):
    """Run a bounded batch through a private, ephemeral VEK queue; never an existing DB."""
    if adapter is None:
        adapter = LocalModelAdapter()
    if type(adapter) is not LocalModelAdapter:
        raise TypeError("only local synthetic adapter permitted")
    adapter.require_pilot(mode)  # disabled before creating or claiming anything
    if type(payloads) not in (list, tuple) or not 1 <= len(payloads) <= MAX_TASKS:
        raise ValueError("bounded synthetic batch required")
    for payload in payloads:
        if type(payload) is not str:
            raise TypeError("string fixture required")
        try:
            if not 0 < len(payload.encode("utf-8")) <= MAX_INPUT_BYTES:
                raise ValueError("fixture exceeds bound")
        except UnicodeError:
            raise ValueError("invalid fixture encoding") from None
    with tempfile.TemporaryDirectory(prefix="vek08-synthetic-") as directory:
        queue = Queue(Path(directory) / "pilot.sqlite3")
        for index, payload in enumerate(payloads):
            queue.enqueue(f"synthetic-{index}", payload, max_attempts=1)
        evidence = []
        for _ in payloads:
            task = queue.claim(lease_seconds=180)
            if task is None or not queue.transition(task["id"], task["token"], "VERIFYING"):
                raise RuntimeError("claim or fence lost")
            result = adapter.execute(task["payload"], mode=PILOT_MODE)
            if not queue.transition(task["id"], task["token"], result.state):
                raise RuntimeError("terminal fence lost; result not accepted")
            row = queue.get(task["id"])
            evidence.append({"id": row["id"], "state": row["state"], "attempts": row["attempts"],
                             "reason": result.reason, "local_tokens": result.local_tokens})
        if queue.claim() is not None:
            raise RuntimeError("unaccounted task")
        return evidence
