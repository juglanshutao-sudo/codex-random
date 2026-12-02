"""Measure how read transaction lifetimes bound SQLite WAL checkpoint progress."""
import argparse
import json
import math
import platform
import sqlite3
import sys
import tempfile
import time
from contextlib import ExitStack, closing
from pathlib import Path

ORDERS = {
    "older-first": ("A", "B"),
    "newer-first": ("B", "A"),
    "no-reader": ("A", "B"),
}
READ = "SELECT value FROM counter WHERE id=1"


def value(conn):
    return int(conn.execute(READ).fetchone()[0])


def connect(stack, path):
    conn = sqlite3.connect(path, isolation_level=None, timeout=0)
    return stack.enter_context(closing(conn))


def update(writer, new_value):
    writer.execute("BEGIN")
    writer.execute("UPDATE counter SET value=? WHERE id=1", (f"{new_value:016d}",))
    start = time.perf_counter_ns()
    writer.execute("COMMIT")
    return time.perf_counter_ns() - start


def trial(path, branch, spacing):
    with ExitStack() as stack:
        writer = connect(stack, path)
        writer.execute("PRAGMA page_size=4096")
        mode = writer.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if mode != "wal":
            raise RuntimeError(f"SQLite returned journal_mode={mode!r}")
        writer.executescript("""
            PRAGMA synchronous=FULL;
            PRAGMA wal_autocheckpoint=0;
            CREATE TABLE counter(id INTEGER PRIMARY KEY, value TEXT NOT NULL);
            INSERT INTO counter VALUES(1,'0000000000000000');
        """)
        settings = {name: writer.execute(f"PRAGMA {name}").fetchone()[0]
                    for name in ("page_size", "synchronous", "wal_autocheckpoint", "journal_mode")}
        if writer.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone() != (0, 0, 0):
            raise RuntimeError("Could not establish an empty WAL")
        readers = {name: connect(stack, path) for name in ("A", "B")}
        marks = {}
        commits = []
        stages = []
        wal = Path(str(path) + "-wal")

        def acquire(name):
            conn = readers[name]
            if branch != "no-reader":
                conn.execute("BEGIN")
            marks[name] = value(conn)

        def write_many(start, stop):
            for n in range(start, stop):
                commits.append(update(writer, n))

        def sample(label, mode="PASSIVE"):
            busy, log, backfilled = writer.execute(f"PRAGMA wal_checkpoint({mode})").fetchone()
            stages.append({
                "stage": label, "mode": mode, "busy": busy, "log": log,
                "backfilled": backfilled, "wal_bytes": wal.stat().st_size,
                "latest": value(writer),
                "readers": {name: value(conn) for name, conn in readers.items()
                            if conn.in_transaction},
            })

        write_many(1, 2)
        acquire("A")
        write_many(2, spacing + 2)
        acquire("B")
        write_many(spacing + 2, 2 * spacing + 2)
        sample("both")
        for name, label in zip(ORDERS[branch], ("first_out", "all_out")):
            if readers[name].in_transaction:
                readers[name].execute("COMMIT")
            sample(label)
        sample("truncated", "TRUNCATE")
    return {"branch": branch, "settings": settings, "marks": marks,
            "commit_ns": commits, "stages": stages}


def run(repeats, spacing, temp_parent=None):
    data = {"schema": 1, "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
            "platform": platform.platform(), "requested": {"repeats": repeats, "spacing": spacing},
            "temp_parent": str(Path(temp_parent or tempfile.gettempdir()).resolve()), "trials": []}
    # Rotate order to distribute filesystem warm-up and host drift across branches.
    with tempfile.TemporaryDirectory(dir=temp_parent) as directory:
        branches = list(ORDERS)
        for r in range(repeats):
            offset = r % len(branches)
            for name in branches[offset:] + branches[:offset]:
                t = trial(Path(directory) / f"{r}-{name}.db", name, spacing)
                t["repeat"] = r + 1
                data["trials"].append(t)
    return data


def nearest(values, q):
    ordered = sorted(values)
    return ordered[math.ceil(q * len(ordered)) - 1]


def hypotheses(trial):
    both, first, released, truncated = trial["stages"]
    delta = first["backfilled"] - both["backfilled"]
    outstanding = first["log"] - first["backfilled"]
    branch = trial["branch"]
    checks = {}
    if branch == "older-first":
        checks["H1 older-first"] = delta > 0 and outstanding > 0
    if branch == "newer-first":
        checks["H1 newer-first"] = delta == 0 and outstanding > 0
    checks["H2"] = (released["busy"] == 0 and released["log"] == released["backfilled"]
                    and released["wal_bytes"] > 0 and truncated["busy"] == 0
                    and truncated["wal_bytes"] == truncated["log"] == truncated["backfilled"] == 0)
    if branch == "no-reader":
        checks["H3"] = all(s["log"] == s["backfilled"] and s["busy"] == 0
                           for s in trial["stages"] if s["mode"] == "PASSIVE")
    return checks


def validate_observations(data):
    requested = data["requested"]
    repeats, spacing = requested["repeats"], requested["spacing"]
    if type(repeats) is not int or type(spacing) is not int or min(repeats, spacing) < 1:
        raise ValueError("invalid requested repeats or spacing")
    keys = set()
    phases = [("both", "PASSIVE"), ("first_out", "PASSIVE"),
              ("all_out", "PASSIVE"), ("truncated", "TRUNCATE")]
    for trial_data in data["trials"]:
        key = trial_data["repeat"], trial_data["branch"]
        if key in keys or key[1] not in ORDERS or not 1 <= key[0] <= repeats:
            raise ValueError(f"unexpected or duplicate trial {key}")
        keys.add(key)
        stages = trial_data["stages"]
        if [(s["stage"], s["mode"]) for s in stages] != phases:
            raise ValueError(f"{key}: incomplete or reordered checkpoint evidence")
        for stage in stages:
            values = [stage[k] for k in ("log", "backfilled", "wal_bytes", "busy")]
            log, filled, size, busy = values
            if (any(type(v) is not int for v in values) or not 0 <= filled <= log
                    or size < 0 or busy not in (0, 1)):
                raise ValueError(f"{key} {stage['stage']}: invalid checkpoint observation {values}")
        times = trial_data["commit_ns"]
        if len(times) != 2 * spacing + 1 or any(type(t) is not int or t < 0 for t in times):
            raise ValueError(f"{key}: incomplete commit timing evidence")
    if len(keys) != repeats * len(ORDERS):
        raise ValueError("missing trial evidence")


def report(data):
    validate_observations(data)
    print(f"SQLite {data['sqlite']} | Python {data['python']} | {data['platform']}")
    print("run  branch        phase       busy  log  filled  pending   WAL bytes  latest  A/B")
    outcomes = {}
    for t in data["trials"]:
        for s in t["stages"]:
            readers = "/".join(str(s["readers"].get(name, "-")) for name in ("A", "B"))
            print(f"{t['repeat']:>3}  {t['branch']:<12}  {s['stage']:<10}  {s['busy']:>4} "
                  f"{s['log']:>4} {s['backfilled']:>7} {s['log'] - s['backfilled']:>8} "
                  f"{s['wal_bytes']:>11} {s['latest']:>7}  {readers}")
        for h, passed in hypotheses(t).items():
            outcomes.setdefault(h, []).append(passed)
    print("\nCOMMIT only, nearest-rank microseconds")
    for t in data["trials"]:
        samples = t["commit_ns"]
        print(f"run {t['repeat']} {t['branch']:<12} n={len(samples)} "
              f"p50={nearest(samples, .50)/1000:.1f} p99={nearest(samples, .99)/1000:.1f}")
    print("\nPredictions met (trials)")
    for h, results in sorted(outcomes.items()):
        print(f"{h}: {sum(results)}/{len(results)}")


def positive(text):
    n = int(text)
    if n < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    measure = commands.add_parser("run", help="write raw JSON to stdout")
    measure.add_argument("--repeats", type=positive, default=3)
    measure.add_argument("--spacing", type=positive, default=64,
                         help="commits between acquisitions and after B (default 64)")
    measure.add_argument("--temp-parent", type=Path, help="parent directory for disposable databases")
    view = commands.add_parser("report", help="print a saved run's ledger and observed results")
    view.add_argument("json_path", type=Path)
    args = parser.parse_args()
    if args.command == "run":
        data = run(args.repeats, args.spacing, args.temp_parent)
        json.dump(data, sys.stdout, indent=2)
        print()
    else:
        try:
            report(json.loads(args.json_path.read_text()))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            parser.exit(2, f"Cannot report measurements: {exc}\n")


if __name__ == "__main__":
    main()
