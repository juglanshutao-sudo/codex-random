"""Time watermark-only work with a fixed backlog, excluding its construction."""
import argparse
import importlib.util
import json
import platform
import sys
from pathlib import Path
from statistics import median
from time import perf_counter


def run(engine, windows, watermarks):
    obj = engine(width=10, grace=5)
    for i in range(windows):
        obj.apply(dict(op="event", key=f"g{i:05}", time=1000000, value=1))
    before = perf_counter()
    for t in range(watermarks):
        assert obj.apply(dict(op="watermark", time=t)) == []
    elapsed = perf_counter() - before
    assert len(obj.buckets) == windows
    drained = obj.apply(dict(op="watermark", time=2000000))
    assert len(drained) == windows and not obj.buckets
    return elapsed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("implementation", help="path to engine.py")
    parser.add_argument("--windows", type=int, default=4000)
    parser.add_argument("--watermarks", type=int, default=250)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(args.implementation).resolve().parent))
    spec = importlib.util.spec_from_file_location("bench_impl", args.implementation)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    samples = [run(mod.Engine, args.windows, args.watermarks) for _ in range(5)]
    print(json.dumps(dict(windows=args.windows, watermarks=args.watermarks, samples_seconds=samples,
                          median_seconds=median(samples), python=platform.python_version())))
