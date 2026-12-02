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
