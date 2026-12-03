"""Check exact-zero semantics and preserve a resolvable neighboring ratio through the CLI."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = {
    "exact_one_half": [(1,2,1,2),(3,6,4,4),(5,10,2,1)],
    "exact_one_third": [(i,3*i,i*i+1,1) for i in range(1,9)],
    "near_one_half": [(1,2,1,2),(3,6,4,4),(5,'10.000000000000000000000000000001',2,1)],
    # Two admissible integer ratios with adjacent cross-products and almost 80 matching decimal places.
    "near_one_ultra": [
        (10**39+1,10**39+2,2,7),
        (10**39,10**39+1,2,9),
    ],
}
with tempfile.TemporaryDirectory() as temp:
    for label, rows in CASES.items():
        path = Path(temp)/'input.csv'
        with path.open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['sample','a','b','c','d'])
            w.writerows((i,*row) for i,row in enumerate(rows))
        scales = [str(i+1) for i in range(len(rows))]
        args = [sys.executable,str(ROOT/'closure.py'),str(path),'--pair','a','b','--scales',*scales]
        result = json.loads(subprocess.check_output(args))
        observed = [result['raw_log_difference_vlr']]
        for view in result['views']:
            observed.extend([view['vlr'],view['scaled_vlr']])
        if label.startswith('exact'):
            assert all(v == 0 for v in observed), (label, observed)
        else:
            assert min(observed)>0 and max(observed)/min(observed) < 1+1e-12, (label, observed)
        print(json.dumps(dict(case=label,raw_vlr=observed[0],view_and_scaled_vlr=observed[1:])))
