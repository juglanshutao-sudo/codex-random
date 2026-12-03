"""Run against a project directory supplied as argv[1]. No imports from the product."""
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
for seed in range(200000):
    rng = random.Random(seed)
    means = [math.cos(8 * math.pi * rng.random()) for _ in range(4)]
    if max(means) - min(means) <= 0.01 and abs(sum(means) / 4) > 0.01:
        break
print('First miss in deterministic search of seeds for k=64:', seed, means)
with tempfile.TemporaryDirectory() as folder:
    signal = Path(folder) / 'input.json'
    for name, n, k, a, b, chosen in [('random miss', 32, 64, 1, 0, seed),
                                     ('roundoff', 18, 65535, 1e10, 1e10, 8931)]:
        signal.write_text(json.dumps(dict(constant=0, terms=[[k,a,b]])))
        command = [sys.executable, '-B', str(root/'alias_lab.py'), 'inspect', str(signal),
                   '--n', str(n), '--seed', str(chosen), '--json']
        data = json.loads(subprocess.check_output(command))
        print(name, 'n, k, coefficients, seed:', n, k, a, b, chosen)
        for record in data['results']:
            print({key: record[key] for key in ('method','estimate','diagnostic','wrong','accepted','oracle_delta','calls')})
        if name == 'roundoff':
            print('Independent k mod (N/2,N,2N):', [k % m for m in (n//2,n,2*n)])
