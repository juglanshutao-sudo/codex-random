"""Find integral groups which share all observed prime-field dimensions."""
import argparse
import csv
from collections import defaultdict
from math import comb, prod
from pathlib import Path

from homology import analyze, moore, signature, validate_primes


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def sweep(limit, primes, out):
    """Compute each complex once; examine each growing prefix of the prime list."""
    validate_primes(primes)
    if not 2 <= limit <= 5000:
        raise ValueError("limit must be in 2..5000")
    out.mkdir(exist_ok=True, parents=True)
    observed = []
    samples = []
    for degree in range(1, limit+1):
        result = analyze(moore(degree), primes)
        first = result["integral"][1]
        expected_factors = [] if degree == 1 else [degree]
        if first["free_rank"] != 0 or first["torsion_orders"] != expected_factors:
            raise ArithmeticError(f"H1 at attaching degree {degree} disagrees with Z/{degree}")
        observed_order = prod(first["torsion_orders"])
        sig = signature(result)
        samples.append(sig)
        for p, dimensions in zip(primes, sig):
            predicted = (1, int(degree % p == 0), int(degree % p == 0))
            if dimensions != predicted:
                raise ArithmeticError("field elimination differs from attachment baseline")
            observed.append((degree, observed_order, p, *dimensions))
    write_csv(out/"observations.csv", ["degree", "order_H1", "prime", "H0", "H1", "H2"], observed)
    panels, groups = [], []
    for width in range(1, len(primes)+1):
        label = " ".join(map(str, primes[:width]))
        buckets = defaultdict(list)
        for degree, sig in enumerate(samples, 1):
            buckets[sig[:width]].append(degree)
        collisions = sum(comb(len(ds), 2) for ds in buckets.values())
        pairs = [(ds[1], ds[0]) for ds in buckets.values() if len(ds) > 1]
        smallest = list(reversed(min(pairs))) if pairs else ["", ""]
        panels.append((label, limit, len(buckets), collisions, comb(limit, 2), *smallest))
        for sig, ds in buckets.items():
            pattern = " | ".join(",".join(map(str, dims)) for dims in sig)
            groups.append((label, pattern, len(ds), " ".join(map(str, ds))))
    write_csv(out/"panels.csv", ["primes", "degrees", "signatures", "collision_pairs",
                                "all_pairs", "first_a", "first_b"], panels)
    write_csv(out/"groups.csv", ["primes", "signature_by_prime", "count", "degrees"], groups)
    return panels


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--limit", type=int, default=120)
    cli.add_argument("--primes", type=int, nargs="+", default=[2, 3, 5, 7])
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    try:
        rows = sweep(args.limit, args.primes, args.out)
    except (ValueError, OSError) as error:
        cli.exit(2, f"input error: {error}\n")
    print("primes | signatures | indistinguishable pairs / all pairs | first pair")
    for primes, _, groups, collisions, total, a, b in rows:
        print(f"{primes} | {groups} | {collisions}/{total} | {a},{b}")
