"""Predeclared exhaustive and sampled experiments. Output rows contain actual values."""
import csv
import gzip
import io
import itertools
import json
from collections import Counter
from contextlib import contextmanager
from math import sqrt
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from rank import reduce_rows, structure


SUPPORTS = {
    "cycle4": [[i == j or (i + 1) % 4 == j for j in range(4)] for i in range(4)],
    "triangle4": [[i <= j for j in range(4)] for i in range(4)],
}


@contextmanager
def raw_writer(path, header):
    with path.open("wb") as binary:
        with gzip.GzipFile(fileobj=binary, mode="wb", filename="", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(header)
                yield writer


def exhaust(path):
    totals = []
    with raw_writer(path, ["prime", "a", "b", "c", "d", "field_rank"]) as output:
        for p in (3, 5, 7):
            counts = Counter()
            for a, b, c, d in itertools.product(range(1, p), repeat=4):
                rank = len(reduce_rows([[a, b], [c, d]], 2, p)[2])
                if rank != (1 if (a*d - b*c) % p == 0 else 2):
                    raise ArithmeticError("2x2 determinant disagrees with elimination")
                counts[rank] += 1
                output.writerow([p, a, b, c, d, rank])
            totals.append(dict(prime=p, total=sum(counts.values()), deficient=counts[1],
                               expected=(p-1)**3))
    return totals


def sample_matrix(mask, p, rng, model):
    if model == "independent":
        return [[rng.randrange(1, p) if edge else 0 for edge in row] for row in mask]
    left = [rng.randrange(1, p) for _ in mask]
    right = [rng.randrange(1, p) for _ in mask[0]]
    return [[left[i] * right[j] % p if edge else 0 for j, edge in enumerate(row)]
            for i, row in enumerate(mask)]


def wilson(k, n):
    """Descriptive 95% Wilson interval for an iid Bernoulli proportion."""
    z = 1.95996398454
    mid = (k + z*z/2) / (n + z*z)
    radius = z * sqrt(k * (n-k) / n + z*z/4) / (n+z*z)
    return [round(max(0, mid-radius), 6), round(min(1, mid+radius), 6)]


def sample(path):
    groups = []
    with raw_writer(path, ["support", "prime", "model", "seed", "trial", "field_rank",
                           "nonzero_values_row_major"]) as output:
        for name, mask in SUPPORTS.items():
            size = len(mask)
            bound = len(structure(mask, size)[0])
            if bound != size:
                raise ArithmeticError("control pattern lacks perfect matching")
            for p in (5, 11, 31):
                for model in ("independent", "row_col_factors"):
                    counts = []
                    for seed in range(4):
                        rng = Random(f"rank-study-v1/{name}/{p}/{model}/{seed}")
                        count = 0
                        for trial in range(256):
                            matrix = sample_matrix(mask, p, rng, model)
                            rank = len(reduce_rows(matrix, size, p)[2])
                            count += rank < bound
                            values = [str(v) for row in matrix for v in row if v]
                            output.writerow([name, p, model, seed, trial, rank, " ".join(values)])
                        counts.append(count)
                    total, deficient = 1024, sum(counts)
                    expected = 0 if name == "triangle4" else (1/(p-1) if model == "independent" else 1)
                    groups.append(dict(support=name, prime=p, model=model, structural_rank=bound,
                                       per_seed_deficient=counts, deficient=deficient, total=total,
                                       fraction=deficient/total, expected=expected,
                                       wilson95=wilson(deficient, total)))
    return groups


def run_study(out):
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        temp = Path(temp)
        exact = exhaust(temp / "exhaustive.csv.gz")
        groups = sample(temp / "samples.csv.gz")
        def agrees(row):
            return (row["deficient"] == row["total"] if row["model"] == "row_col_factors"
                    else abs(row["fraction"] - row["expected"]) <= .05)
        report = dict(exhaustive=exact, groups=groups,
                      H1=all(row["deficient"] == row["expected"] for row in exact),
                      H2=all(agrees(row) for row in groups if row["support"] == "cycle4"),
                      control=all(r["deficient"] == 0 for r in groups if r["support"] == "triangle4"))
        (temp / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
        for artifact in temp.iterdir():
            artifact.replace(out / artifact.name)
    return report
