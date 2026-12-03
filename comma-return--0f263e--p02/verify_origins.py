"""Independent LP replay of every post-hoc cut, with both anchor choices."""
import csv
import json
import tempfile
from pathlib import Path
from experiment import corpus
from origins import scan_origins
from verify import oracle

with tempfile.TemporaryDirectory() as directory:
    report = scan_origins(directory)
    for item in ('cuts.csv', 'summary.json'):
        assert (Path(directory)/item).read_bytes() == (Path(__file__).parent/'evidence/origins'/item).read_bytes()
    rows = list(csv.DictReader((Path(directory)/'cuts.csv').open()))
source = dict(corpus())
maximum, count = 0., 0
for row in rows:
    k = int(row['cut_index'])
    ring = source[row['loop']][:-1]
    rotated = ring[k:]+ring[:k]
    for anchor, prefix in ((0, ''), (int(row['retained_anchor_event'])-1, 'retained_')):
        for mode in ('fixed','adaptive'):
            exact = oracle(rotated+rotated[:1], 8., mode=='fixed', anchor)
            maximum = max(maximum, abs(exact-float(row[prefix+mode])))
            count += 1
assert maximum < 1e-5 and report['max_same_anchor_error_cents'] < 1e-6
print(json.dumps(dict(cuts=len(rows), lp_comparisons=count, max_lp_error_cents=maximum,
                      max_same_anchor_error_cents=report['max_same_anchor_error_cents']), indent=2))
