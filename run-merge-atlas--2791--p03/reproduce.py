"""Regenerate the evidence using local inputs and a fixed PRNG seed."""
import argparse
import csv
import io
import json
import random
from pathlib import Path
from tempfile import TemporaryDirectory

import atlas

SEED = 279103
HERE = Path(__file__).resolve().parent


def dump(obj):
    return json.dumps(obj, indent=2) + "\n"


def runs():
    rng = random.Random(SEED)
    source = atlas.corpus()
    cases = {
        "counterexample": [1, 1, 2, 5],
        "short-first-group": [1, 1, 1, 1],
        "fibonacci8": [1, 2, 3, 5, 8, 13, 21, 34],
        "equal32": [1] * 32,
        "elephant32": [256] + [1] * 31,
        "geometric32": [1 << (i // 3) for i in range(32)],
        "bimodal31": [2, 101] * 15 + [2],
        "canterbury": source,
        "canterbury-first8": source[:8],
        "canterbury-sorted": sorted(source),
        "canterbury-reversed": sorted(source, reverse=True),
    }
    for i in range(32):
        shuffled = source.copy()
        rng.shuffle(shuffled)
        cases[f"canterbury-permutation-{i:02d}"] = shuffled
    return cases


def evidence(directory):
    cases = runs()
    (directory / "inputs.json").write_text(dump({"seed": SEED, "byte_lengths": cases}))
    output = io.StringIO()
    columns = ["case", "fanin", "input", "batch_written", "shortest_written", "batch_depth",
               "shortest_depth", "batch_ops", "shortest_ops", "batch_wa", "shortest_wa", "saved_pct"]
    table = csv.writer(output, lineterminator="\n")
    table.writerow(columns)
    exact_budgets = 0
    for name, sizes in cases.items():
        for k in [2, 3, 4, 8]:
            result = atlas.analyze(sizes, k)
            atlas.verify(result)
            exact_budgets += len(result["frontier"] or [])
            base, shortest = result["sequential"], result["shortest"]
            total = sum(sizes)
            saved = 100 * (base["written"] - shortest["written"]) / base["written"]
            table.writerow([name, k, total, base["written"], shortest["written"], base["depth"],
                            shortest["depth"], base["operations"], shortest["operations"],
                            f'{base["written"] / total:.6f}', f'{shortest["written"] / total:.6f}', f"{saved:.6f}"])
    (directory / "comparisons.csv").write_text(output.getvalue())
    for case, k in [("counterexample", 2), ("fibonacci8", 2), ("canterbury-first8", 4)]:
        (directory / f"{case}-certificate.json").write_text(dump(atlas.analyze(cases[case], k)))
    actual = atlas.disk_verify(atlas.analyze(cases["canterbury"], 3))
    (directory / "disk.json").write_text(dump(actual))
    print(f"{len(cases)} input layouts x 4 fan-ins = {len(cases) * 4} comparisons; "
          f"{exact_budgets} budget checks; Canterbury disk SHA-256 {actual['expected_sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check", action="store_true", help="regenerate and compare every evidence file")
    modes.add_argument("--out", type=Path, help="write generated evidence to this directory")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        evidence(args.out)
        return
    with TemporaryDirectory(prefix="atlas-check-") as temp:
        generated = Path(temp)
        evidence(generated)
        for path in sorted(generated.iterdir()):
            snapshot = HERE / "evidence" / path.name
            if path.read_bytes() != snapshot.read_bytes():
                raise SystemExit(f"difference in {path.name}")
            print(f"match {path.name}")


if __name__ == "__main__":
    main()
