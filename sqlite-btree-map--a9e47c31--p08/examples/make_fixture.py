"""Create a deterministic 512-byte-page maintenance sample in a new file."""
import argparse
import sqlite3
from pathlib import Path


def make(path, page_size=512, vacuum="none"):
    # Exclusive creation protects an existing database from accidental changes.
    with path.open("xb"):
        pass
    db = sqlite3.connect(path)
    try:
        db.execute(f"PRAGMA page_size={int(page_size)}")
        db.execute("PRAGMA auto_vacuum=" + {"none":"NONE", "incremental":"INCREMENTAL"}[vacuum])
        db.executescript("""
            CREATE TABLE archive(id INTEGER PRIMARY KEY, label TEXT, body BLOB);
            CREATE INDEX by_label ON archive(label);
            CREATE TABLE settings(k TEXT PRIMARY KEY, v TEXT) WITHOUT ROWID;
        """)
        for i in range(1, 201):
            key = f"{i:03}/" + "x" * (260 + i % 13)
            db.execute("INSERT INTO archive VALUES(?,?,?)", (i, key, bytes(2400 if i % 7 == 0 else i % 50)))
            db.execute("INSERT INTO settings VALUES(?,?)", (key, str(i)))
        db.execute("DELETE FROM archive WHERE id % 4 = 0")
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    make(p.parse_args().path)
