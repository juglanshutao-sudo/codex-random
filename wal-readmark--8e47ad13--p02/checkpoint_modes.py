"""Contrast SQLite checkpoint modes with a pinned snapshot and a zero busy timeout."""
import json
from contextlib import ExitStack, closing
from pathlib import Path
import sqlite3
import tempfile

MODES = ("PASSIVE", "FULL", "RESTART", "TRUNCATE")


def compare(mode, advance):
    with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        path = Path(temp) / "case.db"
        wal = Path(str(path) + "-wal")
        def connection():
            return stack.enter_context(closing(sqlite3.connect(path, isolation_level=None, timeout=0)))
        writer, reader = connection(), connection()
        writer.executescript("""PRAGMA page_size=4096; PRAGMA journal_mode=WAL; PRAGMA wal_autocheckpoint=0;
            CREATE TABLE samples(n); INSERT INTO samples VALUES(0); PRAGMA wal_checkpoint(TRUNCATE);
            UPDATE samples SET n=1;""")
        reader.execute("BEGIN")
        snapshot = reader.execute("SELECT n FROM samples").fetchone()[0]
        if advance:
            writer.execute("UPDATE samples SET n=2")
        def checkpoint():
            busy, log, filled = writer.execute(f"PRAGMA wal_checkpoint({mode})").fetchone()
            return {"busy": busy, "frames": log, "backfilled": filled, "bytes": wal.stat().st_size}
        pinned = checkpoint()
        assert reader.execute("SELECT n FROM samples").fetchone()[0] == snapshot
        reader.execute("COMMIT")
        released = checkpoint()
        return {"mode": mode, "write_after_snapshot": advance, "pinned": pinned, "released": released}


def study():
    return [compare(mode, advance) for advance in (False, True) for mode in MODES]


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
