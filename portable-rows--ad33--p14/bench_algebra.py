"""Time resident row-set algebra and verify every resulting portable file in CRoaring."""
import gc
import hashlib
import json
import platform
import statistics
import sys
import timeit

import pyroaring

from rowset import WIDTH, RowSet, decode

REPETITIONS = 5
LOOPS = 20
KEYS = (0, 1, 2, 3, 90, 65535)
cases = {
    "sparse": (range(11, WIDTH, 997), range(11, WIDTH, 709)),
    "continuous": (range(1000, 52000), range(26000, 61000)),
    "dense": (range(0, WIDTH, 2), range(0, WIDTH, 3)),
}


def input_file(lows):
    columns = pyroaring.BitMap(key * WIDTH + low for key in KEYS for low in lows)
    columns.run_optimize()
    return columns


def measure(func):
    func()
    gc.collect()
    elapsed = timeit.repeat(func, number=LOOPS, repeat=REPETITIONS)
    samples = [round(t * 1e6 / LOOPS, 3) for t in elapsed]
    return dict(samples_us=samples, median_us=statistics.median(samples))


def run():
    results = []
    for case, (left_lows, right_lows) in cases.items():
        ref_a, ref_b = input_file(left_lows), input_file(right_lows)
        left, right = decode(ref_a.serialize()), decode(ref_b.serialize())
        for op, reference in [("and", lambda: ref_a & ref_b), ("or", lambda: ref_a | ref_b),
                              ("diff", lambda: ref_a - ref_b)]:
            def local():
                return left.operation(right, op)

            result = local()
            wire = result.encode()
            native = reference()
            assert pyroaring.BitMap.deserialize(wire) == native
            reopened = decode(native.serialize())
            assert list(reopened) == list(result)
            results.append(dict(distribution=case, op=op, buckets=len(KEYS),
                                left_kind=left.entries[0].kind, right_kind=right.entries[0].kind,
                                result_kind=result.entries[0].kind, cardinality=result.size,
                                bytes=len(wire), sha256=hashlib.sha256(wire).hexdigest(),
                                local=measure(local), croaring=measure(reference)))
    return dict(python=sys.version.split()[0], machine=platform.machine(),
                pyroaring=pyroaring.__version__, croaring=pyroaring.__croaring_version__,
                repetitions=REPETITIONS, operations_per_sample=LOOPS, cases=results)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
