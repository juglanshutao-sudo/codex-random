"""Independent direct enumeration for the public 32-piece synthetic case."""
from decimal import Decimal
from itertools import combinations
from pathlib import Path
import json
import math
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
path = root / 'examples/workshop32.json'
cfg = json.loads(path.read_text())
report = json.loads(subprocess.check_output([sys.executable, '-B', root/'sine_stack.py',
                                             path, '--json']))
length = float(cfg['center_mm'])
height = length * math.sin(math.radians(float(cfg['angle_deg'])))
target = round(height * 10**12)
assert abs(target-report['target_height_fm']) <= 1
sizes = [int(Decimal(b['mm']) * 10**6) for b in cfg['inventory']]
for row in report['by_count']:
    k = row['count']
    stacks = [sum(c) for c in combinations(sizes,k) if sum(c) <= length*10**6]
    err = min(abs(h*10**6-target) for h in stacks)
    best = sorted({h for h in stacks if abs(h*10**6-target) == err})
    assert row['nearest_heights_nm'] == best
    print(f"{k} blocks: {len(stacks)} legal stacks, nearest {best} nm")
print("Pass: every per-count nearest height matches exhaustive enumeration.")

tol = 2.0
report = json.loads(subprocess.check_output([sys.executable, '-B', root/'sine_stack.py',
                                             path, '--json', '--tolerance-arcsec', str(tol)]))
legal, fits = 0, []
for k in range(cfg['max_blocks']+1):
    for subset in combinations(range(len(sizes)), k):
        h = sum(sizes[i] for i in subset)
        if h > length * 10**6:
            continue
        legal += 1
        bound = sum(cfg['inventory'][i]['bound_nm'] for i in subset)
        bound += max(0,k-1)*cfg['joint_bound_nm']
        ratios = ((h-bound)/(length*10**6+cfg['center_bound_nm']),
                  (h+bound)/(length*10**6-cfg['center_bound_nm']))
        if not 0 <= ratios[0] <= ratios[1] <= 1:
            continue
        worst = max(abs(math.degrees(math.asin(r))-float(cfg['angle_deg']))*3600 for r in ratios)
        if worst <= tol:
            fits.append((k,worst,subset))
k, worst, subset = min(fits)
got = report['tolerance']['stack']
assert len(got['pieces']) == k
assert abs(got['worst_angle_error_arcsec'] - worst) < 1.e-8
assert got['pieces'] == [cfg['inventory'][i]['id'] for i in subset]
print(f"Tolerance ±{tol} arcsec: {len(fits)} of {legal} legal stacks fit.")
print(f"Direct optimum {got['pieces']}, {k} blocks, worst error {worst:.8f} arcsec.")
print(f"Planner examined {report['tolerance']['heights_examined']} distinct count/height pairs within the tolerance band.")
