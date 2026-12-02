"""Compare each public example with its checked-in expected report."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
cases = [('balanced', 0), ('offset', 1), ('unmeasurable', 1)]
for name, code in cases:
    result = subprocess.run(
        [sys.executable, '-B', str(ROOT / 'tally.py'), str(ROOT / 'examples' / f'{name}.xml'), '--json'],
        capture_output=True,
    )
    if result.returncode != code:
        sys.exit(f'{name}: expected return code {code}, received {result.returncode}')
    data = json.loads(result.stdout)
    expected = json.loads((ROOT / 'evidence' / f'{name}.json').read_text())
    if data != expected:
        sys.exit(f'{name}: report differs from evidence/{name}.json')
    print(f"{name}: {data['status']}, findings={len(data['findings'])}, "
          f"measured EUR={data['group']['measured_eur']}, exit={code}")
