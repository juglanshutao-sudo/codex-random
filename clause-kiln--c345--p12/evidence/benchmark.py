"""Benchmark a kiln.py file. Times include evaluate() only, using median of three runs."""
import argparse
import importlib.util
import platform
import statistics
import sys
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--engine", type=Path, default=Path(__file__).resolve().parents[1] / "kiln.py")
parser.add_argument("--expect-one", action="store_true", help="require one completed join per case")
args = parser.parse_args()
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(args.engine.resolve().parent))
spec = importlib.util.spec_from_file_location("kiln_bench_target", args.engine)
engine = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = engine
spec.loader.exec_module(engine)
print(f"Python {platform.python_version()}; evaluate() only; median of 3; milliseconds")
print("body / completed join witnesses / median ms / round history")
for width in (4, 6, 8):
    body = ", ".join(f"p(X{i})" for i in range(width))
    program = engine.Parser(f"p(a). p(b). p(c). p(d). found() :- {body}.").program()
    times = []
    for _ in range(3):
        start = time.perf_counter_ns()
        proofs, rounds = engine.evaluate(program)
        times.append((time.perf_counter_ns() - start) / 1_000_000)
    # Count yields in a separate untimed execution, with the same input and engine.
    count = [0]
    original_join = engine.join

    def counted(*args, **kwargs):
        for result in original_join(*args, **kwargs):
            count[0] += 1
            yield result

    engine.join = counted
    try:
        counted_proofs, counted_rounds = engine.evaluate(program)
    finally:
        engine.join = original_join
    assert proofs == counted_proofs and rounds == counted_rounds == [4, 1, 0]
    assert proofs["found", ()].parents == (("p", ("a",)),) * width
    if args.expect_one:
        assert count[0] == 1, (width, count[0])
    print(f"{width} / {count[0]} / {statistics.median(times):.3f} / {rounds}")
