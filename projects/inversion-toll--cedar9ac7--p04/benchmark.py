"""Time exact aggregate with 8 witnesses against a complete pair scan."""
import platform
import random
import sys
import time
from toll import Job, audit, pair_ledger

print(platform.platform(), sys.version.split()[0])
for n in (256, 1024, 4096, 65536):
    rng = random.Random(9164)
    jobs = [Job(str(i), rng.randrange(1,1000), 1, rng.randrange(1,100)) for i in range(n)]
    start = time.perf_counter()
    charges, count, _ = audit(jobs, 8)
    quick = time.perf_counter()-start
    if n <= 4096:
        start = time.perf_counter()
        exact, slow_count, _ = pair_ledger(jobs, 8)
        slow = time.perf_counter()-start
        assert (sum(charges),count) == (exact,slow_count)
        slow_text = f"{slow:.5f}"
    else:
        slow_text = "omitted"
    print(f"n={n} total={sum(charges)} inversions={count} aggregate_s={quick:.5f} pair_scan_s={slow_text}")
