"""Single-writer command journal. Context lifetime is one counter operation."""
import json
import sqlite3


class Journal:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.db = sqlite3.connect(self.path, isolation_level=None, timeout=15)
        try:
            self.db.execute("CREATE TABLE IF NOT EXISTS journal(seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
            self.db.execute("BEGIN IMMEDIATE")
        except BaseException:
            self.db.close()
            raise
        return self

    def records(self):
        return [json.loads(row[0]) for row in self.db.execute("SELECT payload FROM journal ORDER BY seq")]

    def append(self, record):
        self.db.execute("INSERT INTO journal(payload) VALUES(?)",
                        (json.dumps(record, sort_keys=True, ensure_ascii=False),))

    def __exit__(self, error, *_):
        try:
            if error:
                self.db.rollback()
            else:
                self.db.commit()
        finally:
            self.db.close()
