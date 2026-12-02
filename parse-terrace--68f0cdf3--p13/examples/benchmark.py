"""Benchmark the full CLI and the parse kernel on the independent review fixture."""
import argparse
import hashlib
import importlib.util
import json
import math
import platform
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--cli", type=Path, default=ROOT/"terrace.py")
    args.add_argument("--repeats", type=int, default=5)
    options = args.parse_args()
    if options.repeats < 1:
        args.error("--repeats must be positive")
    cli = options.cli.resolve()
    spec = importlib.util.spec_from_file_location("measured_terrace", cli)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    print(f"Python {platform.python_version()}; median of {options.repeats} runs; milliseconds")
    print("tokens extra nodes families count          parse_ms  cli_ms  report_sha256")
    base = json.loads((ROOT/"examples/catalan.json").read_text())
    with TemporaryDirectory(dir=ROOT) as folder:
        path = Path(folder)/"grammar.json"
        for n in (18, 40):
            tokens = ["a"] * n
            expected = math.comb(2*n-2, n-1) // n
            base_digest = None
            for extra in (0, 1200):
                noise = [{"lhs":f"U{i}", "pair":[f"U{i}", f"U{i}"]} for i in range(extra)]
                document = {"start":"S", "rules":base["rules"] + noise}
                grammar = module.Grammar(document)
                path.write_text(json.dumps(document), encoding="utf-8")
                command = [sys.executable, "-B", str(cli), str(path), json.dumps(tokens),
                           "--chart", "--tree", "1", "--tree", str(expected), "--json"]
                kernel_ms, cli_ms = [], []
                for _ in range(options.repeats):
                    t0 = perf_counter()
                    forest = grammar.parse(tokens)
                    kernel_ms.append((perf_counter()-t0)*1000)
                    assert forest.count == expected
                    t0 = perf_counter()
                    output = subprocess.check_output(command)
                    cli_ms.append((perf_counter()-t0)*1000)
                    data = json.loads(output)
                    assert [w["steps"][0]["split"] for w in data["witnesses"]] == [1,n-1]
                    assert int(data["count"]) == expected
                    digest = hashlib.sha256(output).hexdigest()
                    if base_digest is None:
                        base_digest = digest
                    assert digest == base_digest, "full chart, ranks, or stdout changed"
                print(n, extra, data["nodes"], data["families"], expected,
                      f"{median(kernel_ms):.3f}", f"{median(cli_ms):.3f}", digest)


if __name__ == "__main__":
    main()
