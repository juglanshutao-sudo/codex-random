"""Three-run median of full CLI calls, including UTF-8 CSV and JSON I/O."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]


def measure(name, width, rows):
    header = "object," + ",".join(f"a{i}" for i in range(width)) + "\n"
    data = header + "".join(
        f"r{k}," + ",".join(str(row >> i & 1) for i in range(width)) + "\n"
        for k, row in enumerate(rows)
    )
    elapsed = []
    for _ in range(3):
        start = perf_counter()
        result = subprocess.run([sys.executable, "-B", str(ROOT / 'premise_vault.py'), "basis", "-"],
                                input=data, capture_output=True, text=True, check=True)
        elapsed.append(perf_counter() - start)
    print(f'{name}: {len(rows)} objects, {len(json.loads(result.stdout)["rules"])} rules, '
          f'median={median(elapsed):.4f}s, runs={[round(t, 4) for t in elapsed]}')


if __name__ == "__main__":
    signatures = [2047 ^ (1 << i) for i in range(11)]
    measure("contranominal", 11, signatures)
    measure("contranominal clones", 11, [s for s in signatures for _ in range(500)])
    # A nested chain has few intents despite having 65,536 attribute subsets.
    measure("nested 16", 16, [(1 << i) - 1 for i in range(17)])
