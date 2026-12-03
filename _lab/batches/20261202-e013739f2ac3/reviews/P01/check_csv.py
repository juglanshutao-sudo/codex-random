"""Independent check of the published estimates and evidence ingestion."""
import csv
import math
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

project = Path(sys.argv[1]).resolve()
with (project / 'evidence/replicates.csv').open() as stream:
    reader = csv.DictReader(stream)
    fields, rows = reader.fieldnames, list(reader)
assert len(rows) == 720
for period, global_weight, two_weight in [(4, .85, -1), (0, -1, 1)]:
    data = {(r['policy'], int(r['seed'])): float(r['mean_wait']) for r in rows
            if float(r['rho']) == .85 and float(r['period']) == period}
    diff = [global_weight * data['global', s] + two_weight * data['two', s] for s in range(8100, 8120)]
    m = statistics.mean(diff)
    d = 2.093024 * statistics.stdev(diff) / math.sqrt(20)
    print(f'period={period} mean={m:.6f}; interval={m-d:.6f},{m+d:.6f}')

with tempfile.TemporaryDirectory() as folder:
    bad = [{**r, 'servers': '3'} for r in rows]
    with (Path(folder) / 'replicates.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(bad)
    result = subprocess.run([sys.executable, '-B', 'run.py', 'summarize', folder],
                            cwd=project, capture_output=True, text=True)
    print('three-server relabelled archive, exit', result.returncode)
