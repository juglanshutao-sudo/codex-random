"""Measure end-to-end solve on in-memory, singleton-release chains."""
import argparse
import importlib.util
import json
import platform
import statistics
import sys
from pathlib import Path
from time import perf_counter

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--module", type=Path, default=Path(__file__).resolve().parents[1] / "cairn.py")
cli.add_argument("--version", required=True, help="human label for the measured implementation")
args = cli.parse_args()
sys.path.insert(0, str(args.module.resolve().parent))
spec = importlib.util.spec_from_file_location("measured_cairn", args.module)
target = importlib.util.module_from_spec(spec)
spec.loader.exec_module(target)
runs = []
for length in (1000, 2000, 4000, 8000):
    cat = {str(i): [{"label": "v", "requires": [{"package": str(i+1), "allow": "*"}] if i+1<length else []}]
           for i in range(length)}
    roots = [{"package": "0", "allow": "*"}]
    target.solve(cat, roots)
    times = []
    for _ in range(5):
        start = perf_counter()
        result = target.solve(cat, roots)
        times.append(perf_counter() - start)
        assert len(result) == length and all(result[str(i)] == "v" for i in range(length))
    runs.append({"packages": length, "seconds": times, "median_seconds": statistics.median(times)})
print(json.dumps({"version": args.version, "python": sys.version.split()[0], "platform": platform.system(),
                  "cpu": platform.machine(), "warmups_per_size": 1, "runs": runs}, indent=2))
