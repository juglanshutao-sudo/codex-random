"""Reproduce the preregistered census and export its raw integer counts."""
import argparse
import csv
import gzip
import io
import json
from collections import Counter
from fractions import Fraction
from itertools import permutations
from math import comb, factorial
from pathlib import Path
from random import Random

from rook import analyze, rook_numbers


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def permutation_boards(n):
    return [sum(1 << (n*r+c) for r, c in enumerate(p)) for p in permutations(range(n))]


def unpack(mask, n):
    return tuple((mask >> (n*r)) & ((1 << n)-1) for r in range(n))


def audit(mask, n, permutation_masks):
    result = analyze(unpack(mask, n), include_hits=True)
    hits = [0] * (n + 1)
    for placement in permutation_masks:
        hits[(mask & placement).bit_count()] += 1
    require(result["legal"] == hits[0], f"permutation mismatch for {n=} {mask=}")
    for k, calculated in enumerate(result["rook_numbers"]):
        extensions = sum(comb(j, k) * hits[j] for j in range(k, n+1))
        recovered, remainder = divmod(extensions, factorial(n-k))
        require(remainder == 0 and recovered == calculated,
                f"rook coefficient k={k} on {n=} {mask=}: expected {recovered}, got {calculated}")
    require(result["hit_counts"] == hits, f"full hit distribution mismatch for {n=} {mask=}")
    return result


def stratified_mean(n, m):
    available = n*n-n
    safe_subsets = comb(available, m) if m <= available else 0
    return Fraction(factorial(n) * safe_subsets, comb(n*n, m))


def remember(first, key, n, m, mask, count, best):
    initial_mask, initial_count = first.setdefault(key, (mask, count))
    if count != initial_count:
        candidate = (n, m, mask, initial_mask, initial_count, count)
        if best is None or candidate < best:
            return candidate
    return best


def census(out):
    histogram = Counter()
    witnesses = {"density": None, "margins": None}
    with (out / "boards.csv.gz").open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as zipped, io.TextIOWrapper(zipped, encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("n", "forbidden_mask_decimal", "forbidden_cells", "legal"))
        for n in range(1, 5):
            perms = permutation_boards(n)
            first_density, first_margins = {}, {}
            for mask in range(1 << (n*n)):
                result = audit(mask, n, perms)
                count = result["legal"]
                m = mask.bit_count()
                writer.writerow((n, mask, m, count))
                histogram[n,m,count] += 1
                witnesses["density"] = remember(first_density, m, n, m, mask, count, witnesses["density"])
                key = (result["row_degrees"], result["column_degrees"])
                witnesses["margins"] = remember(first_margins, key, n, m, mask, count, witnesses["margins"])
    density_rows = []
    with (out / "histogram.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("n", "forbidden_cells", "legal", "boards"))
        for (n,m,count), multiplicity in sorted(histogram.items()):
            writer.writerow((n,m,count,multiplicity))
    for n in range(1, 5):
        for m in range(n*n+1):
            hist = {k:v for (size, cells, k),v in histogram.items() if (size,cells) == (n,m)}
            size = sum(hist.values())
            mean = Fraction(sum(k*v for k,v in hist.items()), size)
            require(size == comb(n*n,m) and mean == stratified_mean(n,m), f"density stratum {n}, {m}")
            density_rows.append(dict(n=n, forbidden=m, boards=size, zero=hist.get(0,0),
                                     minimum=min(hist), maximum=max(hist), mean=str(mean)))
    decoded = {}
    for label, record in witnesses.items():
        require(record is not None, f"no counterexample for {label}")
        n, m, right, left, a, b = record
        decoded[label] = dict(n=n, forbidden=m, masks=[left,right], legal=[a,b])
    return dict(boards=sum(histogram.values()), strata=density_rows, first_counterexamples=decoded)


def larger_samples(out):
    rng = Random(1202)
    records = []
    for n in (5,6,7):
        perms = permutation_boards(n)
        for trial in range(25):
            m = n*n*trial//24
            mask = sum(1 << i for i in rng.sample(range(n*n),m))
            original = audit(mask, n, perms)
            row_order = rng.sample(range(n), n)
            col_order = rng.sample(range(n), n)
            relabeled = tuple(sum(((mask >> (n*i+j)) & 1) << c for c,j in enumerate(col_order))
                              for i in row_order)
            changed = analyze(relabeled)
            require(original["rook_numbers"] == changed["rook_numbers"], "relabel mismatch")
            records.append((n,trial,mask,m,original["legal"]))
    with (out / "samples.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("n","trial","forbidden_mask_decimal","forbidden_cells","legal"))
        writer.writerows(records)
    return len(records)


def controls():
    for n in range(1,9):
        full = (1<<n)-1
        require(analyze((0,)*n)["legal"] == factorial(n), "empty board")
        require(analyze((full,)+(0,)*(n-1))["legal"] == 0, "blocked row")
        diagonal = tuple(1<<i for i in range(n))
        require(rook_numbers(diagonal) == [comb(n,k) for k in range(n+1)], "diagonal")
        for a in range(n+1):
            for b in range(n+1):
                rows = ((1<<b)-1,)*a + (0,)*(n-a)
                expected = [comb(a,k)*comb(b,k)*factorial(k) for k in range(n+1)]
                require(rook_numbers(rows) == expected, f"rectangle {a}×{b}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory for census, checks and summaries")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    controls()
    data = census(args.output)
    data["seeded_boards"] = larger_samples(args.output)
    (args.output / "summary.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    print("Census boards", data["boards"], "| density strata", len(data["strata"]),
          "| seeded and relabeled", data["seeded_boards"])
    for kind, case in data["first_counterexamples"].items():
        print(kind, case)


if __name__ == "__main__":
    main()
