import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from adapters.codex import CodexAdapter
from orchestrator.task_queue import Queue
from orchestrator.scheduler import Scheduler

class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"queue.db"
        self.q=Queue(self.path)

    def test_persistent_mixed_queue(self):
        for key,payload in (("a","mock:pass"),("b","mock:fail"),("c","mock:pass")):
            self.q.enqueue(key,payload)
        s=Scheduler(self.q)
        self.assertTrue(s.step())
        s=Scheduler(Queue(self.path))
        self.assertTrue(s.step())
        self.assertTrue(s.step())
        self.assertFalse(s.step())
        self.assertEqual([self.q.get(k)["state"] for k in "abc"],["DONE","FAILED","DONE"])
        self.assertEqual([self.q.get(k)["attempts"] for k in "abc"],[1,1,1])

    def test_recovery_end_to_end(self):
        self.q.enqueue("a","mock:pass",2)
        with patch("orchestrator.task_queue.time.time",return_value=100):
            old=self.q.claim(1)
            self.assertTrue(self.q.transition("a",old["token"],"VERIFYING"))
        with patch("orchestrator.task_queue.time.time",return_value=102):
            self.assertTrue(Scheduler(Queue(self.path)).step())
        self.assertEqual(self.q.get("a")["state"],"DONE")
        self.assertEqual(self.q.get("a")["attempts"],2)
        self.assertFalse(self.q.transition("a",old["token"],"DONE"))

    def test_real_mode_denied(self):
        for mode in ("real","live","codex","",None):
            with self.assertRaises(PermissionError):
                CodexAdapter().execute("mock:pass",mode=mode)

    def test_payload_is_data_not_command(self):
        with patch("subprocess.Popen",side_effect=AssertionError("process forbidden")), patch("socket.socket",side_effect=AssertionError("network forbidden")):
            self.q.enqueue("a","echo synthetic")
            self.assertTrue(Scheduler(self.q).step())
        self.assertEqual(self.q.get("a")["state"],"FAILED")

    def test_adapter_mock_contract(self):
        self.assertTrue(CodexAdapter().execute("mock:pass").passed)
        self.assertFalse(CodexAdapter().execute("mock:fail").passed)
        self.assertEqual(CodexAdapter().execute("mock:pass").mode,"mock")
        with self.assertRaises(TypeError):
            CodexAdapter().execute(None)
