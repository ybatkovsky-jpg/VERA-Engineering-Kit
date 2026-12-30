import tempfile
import unittest
import sqlite3
import multiprocessing as mp
import time
from contextlib import closing
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from orchestrator.task_queue import Queue

def claim_worker(path, start, output):
    start.wait(20)
    output.put(Queue(path).claim(60))

def crash_worker(path, output, stop):
    q = Queue(path)
    task = q.claim(3)
    output.put(task)
    stop.wait(60)

class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"queue.db"
        self.q=Queue(self.path)

    def expire(self):
        with closing(sqlite3.connect(self.path)) as c, c:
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

    def test_multiprocess_claim(self):
        self.q.enqueue("a","synthetic")
        ctx=mp.get_context("spawn")
        start=ctx.Event()
        output=ctx.Queue()
        workers=[ctx.Process(target=claim_worker,args=(self.path,start,output)) for _ in range(6)]
        try:
            for p in workers:
                p.start()
            start.set()
            results=[output.get(timeout=30) for _ in workers]
            for p in workers:
                p.join(15)
                self.assertEqual(p.exitcode,0)
            self.assertEqual(sum(t is not None for t in results),1)
            self.assertEqual(self.q.get("a")["attempts"],1)
        finally:
            for p in workers:
                if p.pid is not None:
                    if p.is_alive():
                        p.terminate()
                    p.join()
                    p.close()
            output.close()
            output.join_thread()

    def test_crash_and_real_lease_expiry(self):
        self.q.enqueue("a","synthetic",2)
        ctx=mp.get_context("spawn")
        output=ctx.Queue()
        stop=ctx.Event()
        p=ctx.Process(target=crash_worker,args=(self.path,output,stop))
        p.start()
        try:
            old=output.get(timeout=30)
            self.assertIsNotNone(old)
            p.terminate()
            p.join(15)
            self.assertFalse(p.is_alive())
            self.assertNotEqual(p.exitcode,0)
            deadline=time.monotonic()+15
            while time.time()<old["expires"] and time.monotonic()<deadline:
                time.sleep(0.05)
            self.assertGreaterEqual(time.time(),old["expires"])
            self.assertEqual(self.q.recover(),1)
            new=self.q.claim()
            self.assertEqual(new["attempts"],2)
            self.assertNotEqual(old["token"],new["token"])
            self.assertFalse(self.q.renew("a",old["token"]))
            self.assertFalse(self.q.transition("a",old["token"],"VERIFYING"))
        finally:
            if p.is_alive():
                p.terminate()
            p.join()
            p.close()
            output.close()
            output.join_thread()

    def test_stale_verifying(self):
        self.q.enqueue("a","synthetic",2)
        old=self.q.claim()
        self.assertTrue(self.q.transition("a",old["token"],"VERIFYING"))
        self.expire()
        self.assertFalse(self.q.transition("a",old["token"],"DONE"))
        self.assertFalse(self.q.renew("a",old["token"]))
        self.assertEqual(self.q.recover(),1)
        new=self.q.claim()
        self.assertNotEqual(old["token"],new["token"])
        self.assertTrue(self.q.transition("a",new["token"],"VERIFYING"))
        self.assertFalse(self.q.transition("a",old["token"],"DONE"))
        self.assertTrue(self.q.transition("a",new["token"],"DONE"))

if __name__=="__main__":
    unittest.main()
