"""Mock-only scheduler. No subprocess, network or external side effects."""
import time
from adapters.codex import CodexAdapter

WATCHDOG_SECONDS = 180

class MockExecutor:
    def execute(self, payload):
        return CodexAdapter().execute(payload).passed

class Scheduler:
    def __init__(self, queue, executor=None, interval=WATCHDOG_SECONDS):
        if not 0 < interval <= 180:
            raise ValueError("invalid watchdog interval")
        self.queue = queue
        self.executor = executor if executor is not None else MockExecutor()
        if type(self.executor) is not MockExecutor:
            raise TypeError("only mock executor permitted")
        self.interval = interval

    def step(self):
        task = self.queue.claim(lease_seconds=360)
        if task is None:
            return False
        task_id, token = task["id"], task["token"]
        if not self.queue.transition(task_id, token, "VERIFYING"):
            return True
        passed = self.executor.execute(task["payload"])
        self.queue.transition(task_id, token, "DONE" if passed else "FAILED")
        return True

    def run(self, stop):
        """Drain immediately; wait interruptibly only when idle."""
        next_watchdog = time.monotonic()
        while not stop.is_set():
            now = time.monotonic()
            if now >= next_watchdog:
                self.queue.recover()
                next_watchdog = now + self.interval
            if not self.step():
                stop.wait(max(0, next_watchdog - time.monotonic()))
