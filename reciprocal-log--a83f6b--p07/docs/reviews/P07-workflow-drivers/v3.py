"""Independent final-workflow acceptance cases through the public CLI."""
from pathlib import Path
import json, csv, io, subprocess, sys, tempfile, collections
from replay import settings, workspace

args = settings()
project = args.project_root
temporary = workspace()
root = project
app = root / 'reciprocal.py'
d = Path(temporary.name)

def cli(*args):
    return subprocess.run([sys.executable, '-B', str(app), *map(str, args)], capture_output=True, text=True, check=True).stdout

def rows(*args):
    return list(csv.DictReader(io.StringIO(cli('--format', 'csv', *args))))

def logfile(st, peer, local, remote, minutes):
    path = d / (st + '.log')
    lines = ['START-OF-LOG: 3.0', 'CONTEST: CQ-WW-CW', 'CALLSIGN: ' + st]
    for t in minutes:
        lines.append(f'QSO: 7024 CW 2026-11-29 18{t:02} {st} 599 {local} {peer} 599 {remote}')
    path.write_text('\n'.join(lines + ['END-OF-LOG:', '']))
    return path

def times(a, b):
    return [logfile('A1Q', 'B2Q', 4, 5, a), logfile('B2Q', 'A1Q', 5, 4, b)]
a, b = times([0] * 25 + [3] * 20, [1] * 21 + [3] * 20)
rs = rows('--minutes', '3', a, b)
n = 0
for r in rs:
    st, rnum = r['source'].split(':')
    i = int(rnum) - 4
    left = st == 'A1Q.log'
    group = i < (25 if left else 21)
    others = range(21 if left else 25) if group else range(21 if left else 25, 41 if left else 45)
    expect = {('B2Q' if left else 'A1Q') + '.log:' + str(4 + j) for j in others}
    assert set(r['peer_sources'].split()) == expect and r['status'] == 'ambiguous'
    assert (r['optional_in_optimum'] == 'True') == (left and group)
    n += len(expect)
print('86 dense rows, directed candidate refs', n, 'optional rows', sum((r['optional_in_optimum'] == 'True' for r in rs)))
assert n == 1850
a, b = times([0] * 500, [0] * 501)
rs = rows('--minutes', '0', a, b)
assert len(rs) == 1001 and {r['status'] for r in rs} == {'manual-cluster'}
print('250,500 potential edges: 1,001 manual rows')
if args.logs is None:
    print('SKIP published four-log subset: supply --logs DIRECTORY (synthetic checks completed).')
    raise SystemExit(0)
logs = [args.logs / name for name in ('2e0cvn.log', 'ha1ag.log', 'om0wr.log', 'vy2tt.log')]
if not all((path.is_file() for path in logs)):
    raise SystemExit('The supplied log directory must contain all four named files; see README.md.')
allr = rows(*logs)
sub = rows('--view', 'submitted', *logs)
issues = rows('--view', 'issues', *logs)
assert len(allr) == 14281 and len(sub) == 18 and (not issues)
by = {r['source']: r for r in allr}
for r in sub:
    peer = by[r['peer_sources']]
    assert peer['peer_sources'] == r['source'] and peer['status'] == r['status'] == 'confirmed' and (r['sent'] == peer['copied']) and (r['copied'] == peer['sent']) and (int(peer['station_minus_peer_min']) == -int(r['station_minus_peer_min']))
print('field 14,281 -> 18 submitted -> 0 issues; 18 symmetric exchanged values and inverse offsets')
names = [sub[0]['worked'], sub[0]['station']]
r = rows('--pair', *names, *logs)
assert set((x['source'] for x in r)) == set((x['source'] for x in sub if {x['station'], x['worked']} == set(names)))
print('pair view rows:', len(r))
