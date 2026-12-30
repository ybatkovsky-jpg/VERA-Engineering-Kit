"""Persistent local queue. Lease fencing protects DB state, not external effects."""
import sqlite3
import time
import uuid
from contextlib import contextmanager

class Queue:
    def __init__(self, path):
        self.path = path
        with self.tx() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY, payload TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'PENDING'
                    CHECK(state IN ('PENDING','RUNNING','VERIFYING','DONE','FAILED','BLOCKED')),
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL CHECK(max_attempts > 0),
                token TEXT, expires REAL
            )""")

    @contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    def enqueue(self, task_id, payload, max_attempts=3):
        with self.tx() as c:
            c.execute("INSERT INTO tasks(id,payload,max_attempts) VALUES(?,?,?)",
                      (task_id,payload,max_attempts))

    def get(self, task_id):
        with self.tx() as c:
            row = c.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def _recover(c, now):
        return c.execute("""UPDATE tasks SET
            state=CASE WHEN attempts>=max_attempts THEN 'FAILED' ELSE 'PENDING' END,
            token=NULL, expires=NULL
            WHERE state IN ('RUNNING','VERIFYING') AND expires<=?""", (now,)).rowcount

    def recover(self):
        with self.tx() as c:
            return self._recover(c,time.time())

    def claim(self, lease_seconds=180):
        if not 0 < lease_seconds <= 86400:
            raise ValueError("invalid lease")
        with self.tx() as c:
            now=time.time()
            self._recover(c,now)
            row=c.execute("""SELECT id FROM tasks WHERE state='PENDING'
                AND attempts<max_attempts ORDER BY rowid LIMIT 1""").fetchone()
            if row is None:
                return None
            c.execute("""UPDATE tasks SET state='RUNNING', attempts=attempts+1,
                token=?, expires=? WHERE id=?""",
                (uuid.uuid4().hex,now+lease_seconds,row['id']))
            return dict(c.execute("SELECT * FROM tasks WHERE id=?",(row['id'],)).fetchone())

    def renew(self, task_id, token, lease_seconds=180):
        if not 0 < lease_seconds <= 86400:
            raise ValueError("invalid lease")
        with self.tx() as c:
            now=time.time()
            return c.execute("""UPDATE tasks SET expires=? WHERE id=? AND token=?
                AND state IN ('RUNNING','VERIFYING') AND expires>?""",
                (now+lease_seconds,task_id,token,now)).rowcount==1

    def transition(self, task_id, token, target):
        allowed={'VERIFYING':('RUNNING',), 'DONE':('VERIFYING',),
                 'FAILED':('RUNNING','VERIFYING'), 'BLOCKED':('RUNNING','VERIFYING'),
                 'PENDING':('RUNNING','VERIFYING')}
        if target not in allowed:
            raise ValueError("invalid target")
        with self.tx() as c:
            row=c.execute("""SELECT * FROM tasks WHERE id=? AND token=?
                AND expires>?""",(task_id,token,time.time())).fetchone()
            if not row or row['state'] not in allowed[target]:
                return False
            if target=='PENDING' and row['attempts']>=row['max_attempts']:
                target='FAILED'
            if target=='VERIFYING':
                c.execute("UPDATE tasks SET state=? WHERE id=?",(target,task_id))
            else:
                c.execute("UPDATE tasks SET state=?,token=NULL,expires=NULL WHERE id=?",
                          (target,task_id))
            return True
