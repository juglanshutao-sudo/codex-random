"""Small independent two-reader feasibility probe. Run in a temporary database."""
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def probe():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "probe.db"
        with (closing(sqlite3.connect(path, isolation_level=None)) as writer,
              closing(sqlite3.connect(path, isolation_level=None)) as old,
              closing(sqlite3.connect(path, isolation_level=None)) as new):
            writer.executescript("""
                PRAGMA journal_mode=WAL;
                PRAGMA wal_autocheckpoint=0;
                CREATE TABLE counter(n INTEGER);
                INSERT INTO counter VALUES (0);
                PRAGMA wal_checkpoint(TRUNCATE);
                UPDATE counter SET n=1;
            """)
            old.execute("BEGIN")
            first = old.execute("SELECT n FROM counter").fetchone()[0]
            writer.execute("UPDATE counter SET n=2")
            new.execute("BEGIN")
            second = new.execute("SELECT n FROM counter").fetchone()[0]
            writer.execute("UPDATE counter SET n=3")

            def checkpoint():
                return writer.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()

            both = checkpoint()
            old.execute("COMMIT")
            one = checkpoint()
            new.execute("COMMIT")
            none = checkpoint()
            return dict(snapshots=[first, second], both=both, newer_only=one, neither=none)


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
