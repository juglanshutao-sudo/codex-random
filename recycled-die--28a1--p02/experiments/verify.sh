#!/usr/bin/env bash
# Run from the project directory in a Bash shell. No dependency installation.
set -euo pipefail
python3 -V
uname -sm
python3 -B -m unittest -v
compare() {
    local reference=$1
    shift
    "$@" | cmp - "$reference"
    echo "相同  $reference"
}
compare evidence/v0.jsonl python3 -B experiments/v0.py
compare evidence/v1-scan.csv python3 -B experiments/v1.py
compare evidence/v2-limit.txt python3 -B die.py 61 14 --cycle-limit 59
compare evidence/v3-census.csv python3 -B experiments/v3.py
compare examples/demo.txt python3 -B die.py 17 8 --bits 10001011101
compare examples/demo.json python3 -B die.py 17 8 --bits 10001011101 --json
python3 -B - <<'PY'
import csv
import json
from pathlib import Path
rows = list(csv.DictReader(Path('evidence/v3-census.csv').open()))
assert [int(x['n']) for x in rows] == list(range(1, 65))
assert all(x['budgets_checked'] == '15' for x in rows)
n17 = rows[16]
assert [n17[k] for k in ('fdr_mean','block_mean','saved_fraction','min_B_1pct_fdr','min_B_1pct_block')] == ['98/17','160/17','31/80','8','35']
print('64 面数 × 2 方法 × 15 深度校准已复现。')
print('V0 算法逐串检查总数', 2 * sum(int(x['tapes_per_method']) for x in rows))
demo = json.loads(Path('examples/demo.json').read_text())
example = json.loads(Path('examples/demo-input.json').read_text())
assert all(demo[k] == example[k] for k in ('n','budget','bits'))
PY
