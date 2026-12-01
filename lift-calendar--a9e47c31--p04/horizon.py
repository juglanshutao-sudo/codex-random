"""Exploratory prefix analysis, using the archived inputs, independent of the generator."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

from disk import metrics, simulate


def hot_traces(path):
    grouped = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["kind"] == "hot":
                grouped[int(row["seed"])].append((int(row["id"]), int(row["arrival"]), int(row["track"])))
    return {seed: [(a, track) for _, a, track in sorted(rows)] for seed, rows in grouped.items()}


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def far_dispatch(arrivals, transfer):
    """First missed same-track service opportunity, or exhaustion of arrivals."""
    for k, arrival in enumerate(arrivals, 1):
        if arrival > k * transfer:
            return k * transfer
    return (len(arrivals) + 1) * transfer


def run(inputs, output):
    traces = hot_traces(inputs)
    output.mkdir(parents=True, exist_ok=True)
    samples, counts = [], []
    for transfer in (1, 2, 3, 4):
        for n in (12, 24, 48, 96):
            changes = []
            for seed, trace in sorted(traces.items()):
                prefix = trace[:n]
                arrivals = [r[0] for r in prefix[2:]]
                look = simulate(prefix, "look", transfer)
                frozen = simulate(prefix, "frozen", transfer)
                first = max(look, key=lambda e: e.wait)
                second = max(frozen, key=lambda e: e.wait)
                far_look = next(e.wait for e in look if e.id == 1)
                far_frozen = next(e.wait for e in frozen if e.id == 1)
                # Algebraic checks use the input arrival times, not simulator clocks.
                assert far_look == far_dispatch(arrivals, transfer) and far_frozen == transfer
                if transfer >= 3:
                    assert first.wait == (n-1)*transfer
                    assert second.wait == (n-1)*transfer + 64 - arrivals[-1]
                    assert metrics(frozen)["seek"] - metrics(look)["seek"] == 32
                change = second.wait - first.wait
                changes.append(change)
                samples.append(dict(n=n, transfer=transfer, seed=seed, far_look=far_look,
                                    far_frozen=far_frozen, worst_look=first.wait, worst_frozen=second.wait,
                                    id_worst_look=first.id, id_worst_frozen=second.id,
                                    last_arrival=arrivals[-1], difference=change))
            counts.append(dict(n=n, transfer=transfer, lower=sum(x < 0 for x in changes),
                               equal=changes.count(0), higher=sum(x > 0 for x in changes),
                               median_difference=median(changes)))
    write_table(output / "horizons.csv", counts)
    write_table(output / "horizon-samples.csv", samples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.inputs, args.output)
