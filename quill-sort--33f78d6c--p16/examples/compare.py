"""A disk-backed SQLite oracle and measured fan-in comparison on synthetic events."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys
import tempfile

CLI = Path(__file__).resolve().parents[1] / 'quill_sort.py'


def run(directory, n):
    path = directory / 'events.jsonl'
    generator = random.Random(1097)
    with sqlite3.connect(directory / 'oracle.sqlite') as db:
        db.execute('PRAGMA temp_store=FILE')
        db.execute('CREATE TABLE event (arrival INTEGER PRIMARY KEY, priority INTEGER, raw BLOB)')
        with path.open('wb') as stream:
            for i in range(n):
                level = generator.randrange(-2, 6)
                event = dict(offset=3_524_241+i, priority=level,
                             account=f"商户{generator.randrange(50)}",
                             operation=generator.choice(['retry', 'charge', 'cancel']),
                             ticket=f'Q-{generator.getrandbits(48):012x}')
                raw = (json.dumps(event, ensure_ascii=False) + '\n').encode()
                db.execute('INSERT INTO event VALUES (?, ?, ?)', (i, level, raw))
                stream.write(raw)
        sql = 'SELECT raw FROM event ORDER BY priority, arrival'
        plan = [row[-1] for row in db.execute('EXPLAIN QUERY PLAN ' + sql)]
        digest = hashlib.sha256()
        for row, in db.execute(sql):
            digest.update(row)
    oracle = digest.hexdigest()
    results = {}
    for fan in (3, 16):
        out = directory / 'sorted.jsonl'
        proc = subprocess.run([sys.executable, str(CLI), str(path), str(out), '--key', 'priority',
                               '--type', 'integer', '--run-bytes', '32768', '--fan-in', str(fan),
                               '--temp-dir', str(directory)], capture_output=True, check=True)
        actual = hashlib.sha256()
        with out.open('rb') as stream:
            for block in iter(lambda: stream.read(65536), b''):
                actual.update(block)
        assert actual.hexdigest() == oracle, 'byte mismatch with SQLite ORDER BY priority, arrival'
        results[str(fan)] = json.loads(proc.stdout)
    return dict(seed=1097, sqlite=sqlite3.sqlite_version, query_plan=plan, sha256=oracle,
                output_matches_sqlite=True, fan_in=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rows', type=int, default=32000)
    args = parser.parse_args()
    if args.rows < 0:
        parser.error('rows must be nonnegative')
    with tempfile.TemporaryDirectory() as temp:
        print(json.dumps(run(Path(temp), args.rows), indent=2))
