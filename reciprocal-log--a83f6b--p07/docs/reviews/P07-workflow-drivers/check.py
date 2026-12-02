"""Independent regression cases through the public CLI."""
from pathlib import Path
import csv, datetime as dt, random, sys, subprocess, tempfile
from collections import Counter
from replay import settings, workspace

args = settings()
project = args.project_root
temporary = workspace()
app = project / 'reciprocal.py'
d = Path(temporary.name)
a = d / 'Club Alpha.log'
b = d / 'Club Bravo.log'

def write(path, times, own, other, zone, rz, exclude=()):
    lines = ['START-OF-LOG: 3.0', 'CONTEST: CQ-WW-SSB', 'CALLSIGN: ' + own]
    for i, t in enumerate(times):
        stamp = dt.datetime(2024, 10, 26, 23, 58) + dt.timedelta(minutes=t)
        lines.append(f"{('X-QSO' if i in exclude else 'QSO')}: 14195 PH {stamp:%Y-%m-%d %H%M} {own} 59 {zone} {other} 59 {rz}")
    path.write_text('\n'.join([*lines, 'END-OF-LOG:', '']), encoding='utf-8-sig')

def brute(x, y, w):
    best = (-1, 0)
    assignments = []

    def visit(i, pairs, used, cost):
        nonlocal best, assignments
        if i == len(x):
            k = (len(pairs), -cost)
            if k > best:
                best = k
                assignments = []
            if k == best:
                assignments.append(set(pairs))
            return
        visit(i + 1, pairs, used, cost)
        for j, t in enumerate(y):
            if j not in used and abs(x[i] - t) <= w:
                visit(i + 1, [*pairs, (i, j)], used | {j}, cost + abs(x[i] - t))
    visit(0, [], set(), 0)
    return assignments
rng = random.Random(619310)
counts = Counter()
nrows = 0
saved = d / 'report.csv'
for case in range(40):
    x = rng.choices(range(9), k=rng.randint(3, 5))
    y = rng.choices(range(9), k=rng.randint(3, 5))
    w = case % 5
    write(a, x, 'DL1AAA/P', 'F2XYZ', 14, 14, exclude=(1,))
    write(b, y, 'F2XYZ', 'DL1AAA/P', 14, 14)
    r = subprocess.run([sys.executable, '-B', str(app), '--format', 'csv', '--minutes', str(w), str(b), str(a)], capture_output=True)
    assert r.returncode == 0, r.stderr
    saved.write_bytes(r.stdout)
    with saved.open(newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(x) + len(y)
    nrows += len(rows)
    plans = brute(x, y, w)
    all_edges = set().union(*plans)
    for rev, (ts, other, here, there) in enumerate([(x, y, a, b), (y, x, b, a)]):
        for i, t in enumerate(ts):
            row = next((row for row in rows if row['source'] == f'{here.name}:{4 + i}'))
            candidates = {pair[1 - rev] for pair in all_edges if pair[rev] == i}
            free = any((not any((pair[rev] == i for pair in plan)) for plan in plans))
            if candidates:
                expected = 'ambiguous' if len(candidates) > 1 or free else 'confirmed'
            else:
                candidates = {k for k, v in enumerate(other) if abs(t - v) <= w}
                expected = 'unpaired-competing' if candidates else 'no-reciprocal'
            assert row['status'] == expected, (case, x, y, w, i, row, expected)
            assert row['peer_sources'] == ' '.join((f'{there.name}:{4 + j}' for j in sorted(candidates, key=lambda j: (other[j], 4 + j))))
            assert row['station_minus_peer_min'] == ' '.join((f'{t - other[j]:+d}' for j in sorted(candidates, key=lambda j: (other[j], 4 + j))))
            assert (row['excluded_by_submitter'] == 'True') == (rev == 0 and i == 1)
            counts[expected] += 1
print('40 independently enumerated schedules,', nrows, 'reopened CSV rows:', dict(counts))
bad = b.read_text(encoding='utf-8-sig').replace('14195 PH', '14195 CW', 1)
b.write_text(bad)
r = subprocess.run([sys.executable, '-B', str(app), str(a), str(b)], capture_output=True, text=True)
print('malformed exit', r.returncode, 'stdout length', len(r.stdout), 'stderr', r.stderr.strip())
assert r.returncode == 2 and (not r.stdout)
