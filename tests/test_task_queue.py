import tempfile
import unittest
import sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from orchestrator.task_queue import Queue

class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"queue.db"
        self.q=Queue(self.path)

    def expire(self):
        with sqlite3.connect(self.path) as c:
            c.execute("UPDATE tasks SET expires=0 WHERE state IN ('RUNNING','VERIFYING')")

    def test_lifecycle(self):
        self.q.enqueue("a","synthetic")
        t=self.q.claim()
        self.assertFalse(self.q.transition("a",t["token"],"DONE"))
        self.assertTrue(self.q.transition("a",t["token"],"VERIFYING"))
        self.assertTrue(self.q.transition("a",t["token"],"DONE"))
        self.assertEqual(self.q.get("a")["state"],"DONE")
        self.assertIsNone(self.q.claim())

    def test_concurrent_claim(self):
        self.q.enqueue("a","synthetic")
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda _:Queue(self.path).claim(),range(16)))
        self.assertEqual(sum(x is not None for x in results),1)

    def test_recovery_and_fencing(self):
        self.q.enqueue("a","synthetic",2)
        old=self.q.claim()
        self.expire()
        new=Queue(self.path).claim()
        self.assertNotEqual(old["token"],new["token"])
        self.assertFalse(self.q.renew("a",old["token"]))
        self.assertFalse(self.q.transition("a",old["token"],"VERIFYING"))
        self.expire()
        self.assertEqual(self.q.recover(),1)
        self.assertEqual(self.q.get("a")["state"],"FAILED")
        self.assertIsNone(self.q.claim())

    def test_retry_limit(self):
        self.q.enqueue("a","synthetic",1)
        t=self.q.claim()
        self.assertTrue(self.q.transition("a",t["token"],"PENDING"))
        self.assertEqual(self.q.get("a")["state"],"FAILED")

    def test_blocked(self):
        self.q.enqueue("a","synthetic")
        t=self.q.claim()
        self.assertTrue(self.q.transition("a",t["token"],"BLOCKED"))
        self.assertIsNone(self.q.claim())

    def test_renew(self):
        self.q.enqueue("a","synthetic")
        t=self.q.claim()
        self.assertTrue(self.q.renew("a",t["token"],360))
        self.assertGreater(self.q.get("a")["expires"],t["expires"])

if __name__=="__main__":
    unittest.main()
