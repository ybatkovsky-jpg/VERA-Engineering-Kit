import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from orchestrator.task_queue import Queue
from orchestrator.scheduler import Scheduler, MockExecutor, WATCHDOG_SECONDS

class FakeStop:
    def __init__(self):
        self.stopped = False
        self.waits = []
    def is_set(self):
        return self.stopped
    def wait(self, seconds):
        self.waits.append(seconds)
        self.stopped = True

class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.q = Queue(Path(self.tmp.name)/"queue.db")

    def test_default_watchdog(self):
        self.assertEqual(WATCHDOG_SECONDS,180)
        stop=FakeStop()
        with patch("orchestrator.scheduler.time.monotonic",return_value=100):
            Scheduler(self.q).run(stop)
        self.assertEqual(stop.waits,[180])

    def test_drains_without_wait_between_tasks(self):
        for i,payload in enumerate(("mock:pass","mock:fail","mock:pass")):
            self.q.enqueue(str(i),payload)
        stop=FakeStop()
        with patch("orchestrator.scheduler.time.monotonic",return_value=100):
            Scheduler(self.q).run(stop)
        self.assertEqual([self.q.get(str(i))["state"] for i in range(3)],
                         ["DONE","FAILED","DONE"])
        self.assertEqual(stop.waits,[180])

    def test_watchdog_recovers_expired_task(self):
        self.q.enqueue("a","mock:pass",2)
        with patch("orchestrator.task_queue.time.time",return_value=100):
            old=self.q.claim(1)
        with patch("orchestrator.task_queue.time.time",return_value=102):
            Scheduler(self.q).run(FakeStop())
        self.assertEqual(self.q.get("a")["state"],"DONE")
        self.assertEqual(self.q.get("a")["attempts"],2)
        self.assertFalse(self.q.transition("a",old["token"],"DONE"))

    def test_no_real_executor(self):
        with self.assertRaises(TypeError):
            Scheduler(self.q,executor=object())

    def test_stop_before_claim(self):
        self.q.enqueue("a","mock:pass")
        stop=FakeStop()
        stop.stopped=True
        Scheduler(self.q).run(stop)
        self.assertEqual(self.q.get("a")["state"],"PENDING")

    def test_invalid_interval(self):
        for value in (0,-1,181):
            with self.assertRaises(ValueError):
                Scheduler(self.q,interval=value)
