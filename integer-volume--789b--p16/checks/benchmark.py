"""Report raw wall-clock timings on identical deterministic inputs, with correctness checks."""
import csv
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check_volume import bareiss
from documents import digest
from volume import solve
from workloads import dense

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["python", "arch", "n", "entry_bits_max", "seed", "sha256", "round", "first",
                 "crt_seconds", "bareiss_seconds", "prime_count", "det_bits"])
for n, bits in [(8,8),(24,8),(24,32),(48,16),(64,8)]:
    seed = n*1000 + bits
    a = dense(n, bits, seed)
    for run in range(3):
        results = {}
        timing = {}
        order = ["crt", "bareiss"] if run % 2 == 0 else ["bareiss", "crt"]
        for name in order:
            start = time.perf_counter()
            results[name] = solve(a, factor=False) if name == "crt" else bareiss(a)
            timing[name] = time.perf_counter() - start
        cert = results["crt"]
        value = results["bareiss"]
        assert int(cert["determinant"]) == value
        writer.writerow([platform.python_version(), platform.machine(), n,
                         max(x.bit_length() for row in a for x in row), seed, digest(a), run+1,
                         order[0], f"{timing['crt']:.6f}", f"{timing['bareiss']:.6f}",
                         len(cert["prime_residues"]), value.bit_length()])
