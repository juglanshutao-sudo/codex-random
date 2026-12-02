"""Fixed, independently authored SQLite queries vs. the logic kernel."""
import itertools
import platform
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from logic import Truth, compare, conjunction, disjunction, negate, truth

with sqlite3.connect(":memory:") as db:
    pairs = list(itertools.product([0, None, 1], repeat=2))
    print(f"Python {platform.python_version()}, SQLite {sqlite3.sqlite_version}")
    for a, b in pairs:
        got = [conjunction(truth(a), truth(b)), disjunction(truth(a), truth(b)),
               negate(truth(a)), compare("=", a, b)]
        row = db.execute("SELECT ? AND ?, ? OR ?, NOT ?, ? = ?", (a,b,a,b,a,a,b)).fetchone()
        assert got == list(map(truth, row))
        print(f"a={a} b={b} AND/OR/NOT a/a=b:", *(v.value for v in got))
    raw, guarded, where_raw, where_guarded = db.execute("""
        WITH t(x) AS (VALUES(NULL))
        SELECT x=1, x IS NOT NULL AND x=1,
               EXISTS(SELECT 1 FROM t WHERE x=1),
               EXISTS(SELECT 1 FROM t WHERE x IS NOT NULL AND x=1)
        FROM t""").fetchone()
    assert (raw, guarded, where_raw, where_guarded) == (None, 0, 0, 0)
    print("NULL counterexample:", raw, guarded, where_raw, where_guarded)
    print("36 truth checks + 1 four-part witness: PASS")
