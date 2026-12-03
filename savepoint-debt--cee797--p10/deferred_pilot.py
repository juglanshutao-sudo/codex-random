"""Observe a failed transaction savepoint release and recovery in SQLite."""
import json
import sqlite3


def measure():
    session = sqlite3.connect(':memory:', isolation_level=None)
    steps = []
    try:
        session.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE parent(id INTEGER PRIMARY KEY);
            CREATE TABLE child(id INTEGER PRIMARY KEY, p INTEGER REFERENCES parent
                               DEFERRABLE INITIALLY DEFERRED);
        """)
        for statement in ["SAVEPOINT outer_tx", "SAVEPOINT inner_edit",
                          "INSERT INTO child VALUES (1, 9)", "RELEASE inner_edit",
                          "RELEASE outer_tx", "INSERT INTO parent VALUES (9)",
                          "RELEASE outer_tx"]:
            try:
                session.execute(statement)
            except sqlite3.IntegrityError as error:
                outcome = error.sqlite_errorname
            else:
                outcome = "ok"
            steps.append(dict(sql=statement, result=outcome, transaction=session.in_transaction,
                              violations=session.execute("PRAGMA foreign_key_check").fetchall()))
    finally:
        session.close()
    assert steps[3]["violations"] == [('child', 1, 'parent', 0)]
    assert steps[4]["result"] == "SQLITE_CONSTRAINT_FOREIGNKEY" and steps[4]["transaction"]
    assert not steps[-1]["transaction"] and not steps[-1]["violations"]
    return dict(sqlite=sqlite3.sqlite_version, steps=steps)


if __name__ == '__main__':
    print(json.dumps(measure(), indent=2))
