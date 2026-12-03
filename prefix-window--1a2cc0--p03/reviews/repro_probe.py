"""Independent reproduction checks against a separately materialized P03 project."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys

folder = Path(sys.argv[1]).resolve()

def measure(*opts):
    result = subprocess.run([sys.executable, "experiment.py", "measure", *map(str, opts)],
                            cwd=folder, text=True, capture_output=True, check=True)
    return json.loads(result.stdout)

# Analytic membership by literal source symbol and sample addresses.
sys.path.insert(0, str(folder))
from receiver import Transmission, qpsk

count = 0
for n in (3, 6, 9):
    for cp in range(n+1):
        for delays in ((0,), (n-1,), (0, n-1), (1, 2)):
            taps = tuple((delay, 1+index*0.27j) for index, delay in enumerate(delays))
            tx = Transmission(qpsk(n, 73), cp, taps)
            width = n+cp
            for off in range(-n+max(delays), n+min(delays)+1):
                addresses = [width+cp+off+k-delay for k in range(n) for delay in delays]
                safe = all(i//width == 1 for i in addresses)
                result = tx.observe(off, 0).metrics
                assert result["safe_nominal"] == safe
                if safe:
                    assert result["boundary_residual"] < 1e-13
                count += 1
print("symbol address comparisons", count)
for gain in ("1", "0.999999999", "0.999999997", "0.99"):
    result = measure("--cp", 8, "--offset", -3, "--seed", 7, "--tap", "0:1", "--tap", "4:"+gain)
    print(gain, {k:result[k] for k in ("safe_nominal","masked_bins","evm_timing","boundary_residual")})
    assert result["masked_bins"] == ("4,12,20,28" if gain in ("1","0.999999999") else "")
for name in ("windows.csv.gz","by_condition.csv.gz","basis_witness.csv","complex_holdout.csv","window-response.png","summary.json"):
    assert (folder/"reproduced"/name).read_bytes() == (folder/"evidence/v1"/name).read_bytes(), name
    print("identical", name)
