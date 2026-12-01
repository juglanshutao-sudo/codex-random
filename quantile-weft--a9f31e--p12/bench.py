"""Reproduce index, direct-baseline and resident-memory measurements on Linux."""
import gc
import json
from pathlib import Path
import platform
import random
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from weft import Matrix, SparsePlane

HERE = Path(__file__).resolve().parent
SEED = 71629
SIZES = (8192, 131072)
QUERIES = 64
REPEATS = 3


def rss():
    data = Path("/proc/self/status").read_text().splitlines()
    return {line.split(":")[0]: int(line.split()[1]) * 1024
            for line in data if line.startswith(("VmRSS:", "VmHWM:"))}


def objects_size(index):
    items = [index, index.n, index.keys, index.planes]
    for p in index.planes:
        items.extend([p, p.zeros])
        if isinstance(p, SparsePlane):
            items.extend([p.positions, p.rare_bit])
        else:
            items.extend([p.bits, p.checkpoints])
    return sum(sys.getsizeof(item) for item in {id(x): x for x in items}.values())


def loaded(path):
    gc.collect()
    before = rss()
    start = perf_counter_ns()
    idx = Matrix.decode(path.read_bytes())
    took = perf_counter_ns() - start
    gc.collect()
    return dict(before=before, after=rss(), index_object_bytes=objects_size(idx), load_ns=took)


def timed(function):
    times = []
    for _ in range(REPEATS):
        start = perf_counter_ns()
        result = function()
        times.append(perf_counter_ns() - start)
    return result, times


def worker(n, shape, index_path, storage):
    rng = random.Random(SEED)
    seq = [0 if shape == "constant" or (shape == "skew97" and rng.random() < .97)
           else rng.randrange(-2048, 2048) for _ in range(n)]
    before = rss()
    start = perf_counter_ns()
    idx = Matrix.build(seq, storage)
    build_ns = perf_counter_ns() - start
    after_build = rss()
    index_path.write_bytes(idx.encode())
    load_info = invoke("load", index_path)
    result = dict(storage=storage, shape=shape, n=n, build_ns=build_ns, file_bytes=index_path.stat().st_size,
                  sizes=idx.stats(), before_build=before, after_build=after_build,
                  fresh_loader=load_info, runs=[])
    for width in (16, n // 2):
        qrng = random.Random(SEED + width)
        batch = []
        for _ in range(QUERIES):
            left = qrng.randrange(n - width + 1)
            low = qrng.randrange(-1100, 900)
            batch.append((left, left + width, qrng.randrange(width), low, low + 1000))
        for op in ("kth", "count"):
            if op == "kth":
                def indexed():
                    return [idx.kth(l, r, k) for l, r, k, lo, hi in batch]

                def direct():
                    return [sorted(seq[l:r])[k] for l, r, k, lo, hi in batch]
            else:
                def indexed():
                    return [idx.count(l, r, lo, hi) for l, r, k, lo, hi in batch]

                def direct():
                    return [sum(lo <= x < hi for x in seq[l:r]) for l, r, k, lo, hi in batch]
            # Check and warm both implementations, then alternate timing order by operation.
            if indexed() != direct():
                raise AssertionError((n, shape, width, op))
            if op == "kth":
                answers, idx_ns = timed(indexed)
                oracle, base_ns = timed(direct)
            else:
                oracle, base_ns = timed(direct)
                answers, idx_ns = timed(indexed)
            assert answers == oracle
            result["runs"].append(dict(op=op, width=width, indexed_ns=idx_ns, direct_ns=base_ns,
                                       median_speedup=round(median(base_ns) / median(idx_ns), 3),
                                       mismatches=0))
    return result


def invoke(*args):
    out = subprocess.check_output([sys.executable, "-B", str(HERE / "bench.py"), *map(str, args)])
    return json.loads(out)


if __name__ == "__main__":
    if sys.argv[1:2] == ["load"]:
        data = loaded(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["run"]:
        data = worker(int(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), sys.argv[5])
    else:
        compare = sys.argv[1:] == ["--compare-storage"]
        if not compare and sys.argv[1:]:
            sys.exit("usage: python3 bench.py [--compare-storage]")
        settings = ("packed", "auto") if compare else ("packed",)
        with TemporaryDirectory(dir=HERE) as temp:
            cases = [invoke("run", n, shape, Path(temp) / "bench.qwf", storage)
                     for n in SIZES for shape in ("uniform", "constant", "skew97")
                     for storage in settings]
        data = dict(python=sys.version, platform=platform.platform(), seed=SEED, sizes=SIZES,
                    queries_per_batch=QUERIES, repeats=REPEATS, cases=cases)
    print(json.dumps(data, indent=2))
