"""Reproduce the larger independent optimality comparison. No random inputs."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from demo import huffman_reference
from pottery import optimal_lengths
from tree_cost import tree_minimum


def sweep(directory):
    directory.mkdir(parents=True, exist_ok=True)
    text = (
        "17:08:55 wheel=A6 samples=128 mean_delta=+0.026 status=ok\n"
        "17:08:56 wheel=A7 samples=127 mean_delta=-0.004 status=late\n"
        "Atelier: température 21°C. 工坊记录：传感器偏移。\n"
    ).encode("utf-8")
    fib = [1, 1]
    while len(fib) < 48:
        fib.append(fib[-1]+fib[-2])
    models = {
        "uniform-byte": dict.fromkeys(range(256), 1),
        "rank-square-byte": {s: 1_000_000 // (s + 1)**2 for s in range(256)},
        "signed-residual-byte": {s: 1 + 16_000 // (1 + min(s, 256-s))**3 for s in range(256)},
        "utf8-log": dict(Counter(text)),
        "fibonacci-48": dict(enumerate(fib)),
    }
    encoded = {name: {f"{s:02x}": model[s] for s in sorted(model)} for name, model in models.items()}
    (directory / "audit-models.json").write_text(json.dumps(encoded, indent=2) + "\n")
    active = total = 0
    with (directory / "audit-costs.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["model", "symbols", "cap", "used_max", "ordinary_max", "ordinary_bits",
                         "package_merge_bits", "independent_minimum", "frontier_states"])
        for name, model in models.items():
            ordinary = huffman_reference(model)
            unconstrained = sum(model[s]*d for s,d in ordinary.items())
            tightest = (len(model)-1).bit_length()
            for cap in (tightest, tightest+1, tightest+2, tightest+4):
                lengths = optimal_lengths(model, cap)
                cost = sum(model[s]*d for s,d in lengths.items())
                minimum, states = tree_minimum(model.values(), cap)
                if cost != minimum:
                    raise RuntimeError(f"{name} at cap {cap}: optimum {minimum}, got {cost}")
                writer.writerow([name, len(model), cap, max(lengths.values()), max(ordinary.values()),
                                 unconstrained, cost, minimum, states])
                active += cost > unconstrained
                total += 1
    print(f"independent tree DP matched {total} larger cases; {active} cost more than unrestricted coding")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    sweep(parser.parse_args().directory)
