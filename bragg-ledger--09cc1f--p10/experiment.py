"""Run the fixed finite-domain protocol. Outputs CSV gzip streams and summaries."""
import argparse
import csv
import gzip
import io
import json
from collections import Counter
from contextlib import contextmanager
from fractions import Fraction as Q
from pathlib import Path

from bragg import Cell, direct_float, factors, record, reflections

ORIGIN = (0, 0, 0)
SHIFT = (3, 1, 2)
MONO = ((ORIGIN, Q(1)),)
DIAMOND = MONO + (((1, 1, 1), Q(1)),)
MIXED = (((1, 0, 3), Q(-2, 3)), ((3, 2, 1), Q(5, 7)), ((0, 1, 2), Q(11, 5)))
SHIFTED = tuple((tuple((n+d) % 4 for n, d in zip(pos, SHIFT)), w) for pos, w in MIXED)
BASES = dict(mono=MONO, diamond=DIAMOND, mixed=MIXED, shifted=SHIFTED)
TAUS = tuple(Q(1, 10**n) for n in (2, 4, 6, 8))
DELTAS = tuple(map(Q, ("0", "1", "1/10", "1/100", "1/500", "2/999", "1/1000", "1/10000", "1/10000000000000000")))


@contextmanager
def compressed_table(path, fields):
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
        with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            yield writer


def expanded_oracle(cell, g):
    # Assemble physical positions first from independent conventional-cell lists.
    half = {"P": [(0, 0, 0)], "I": [(0, 0, 0), (1, 1, 1)],
            "F": [(0, 0, 0), (1, 1, 0), (1, 0, 1), (0, 1, 1)]}
    buckets = [Q(0) for _ in range(4)]
    h, k, l = g
    for a, b, c in half[cell.lattice]:
        for (x, y, z), weight in cell.sites:
            index = h*(2*a+x) + k*(2*b+y) + l*(2*c+z)
            buckets[index % 4] += weight
    return buckets[0] - buckets[2], buckets[1] - buckets[3]


def analytical_zero(lattice, g):
    h, k, l = g
    if lattice == "I":
        return (h+k+l) % 2 == 1
    return lattice == "F" and len({h % 2, k % 2, l % 2}) > 1


def verify(out):
    counts = Counter()
    worst = 0
    with compressed_table(out/"validation.csv.gz", (
        "lattice", "basis", "h", "k", "l", "category", "F_re", "F_im", "oracle_re", "oracle_im",
        "direct_re_over_S", "direct_im_over_S", "amplitude_error_over_S")) as writer:
        for lattice in ("P", "I", "F"):
            for name, sites in BASES.items():
                cell = Cell(lattice, sites)
                for g in reflections(5):
                    row = record(cell, g, TAUS[2])
                    f = (row["F_re"], row["F_im"])
                    oracle = expanded_oracle(cell, g)
                    assert f == oracle, (g, cell, f, oracle)
                    assert (row["category"] == "lattice-zero") == analytical_zero(lattice, g)
                    if name == "mono":
                        assert (f == (0, 0)) == analytical_zero(lattice, g)
                    if name == "diamond" and lattice == "F":
                        expected_zero = analytical_zero("F", g) or sum(g) % 4 == 2
                        assert (f == (0, 0)) == expected_zero, g
                    reverse = factors(cell, tuple(-n for n in g))[2]
                    assert reverse == (f[0], -f[1])
                    if name == "shifted":
                        # Quarter turn exp(+i phi) rotates (a,b) to (-b,a).
                        a, b = expanded_oracle(Cell(lattice, MIXED), g)
                        for _ in range(sum(d*n for d, n in zip(SHIFT, g)) % 4):
                            a, b = -b, a
                        assert f == (a, b), (lattice, g)
                    numerical = complex(row["direct_re_over_S"], row["direct_im_over_S"])
                    error = abs(numerical - complex(f[0]/cell.scale, f[1]/cell.scale))
                    assert error < 1e-12, (cell, g, error)
                    worst = max(worst, error)
                    counts[row["category"]] += 1
                    writer.writerow({**{key: row[key] for key in
                                       ("h", "k", "l", "category", "F_re", "F_im",
                                        "direct_re_over_S", "direct_im_over_S")},
                                     "lattice": lattice, "basis": name, "oracle_re": oracle[0],
                                     "oracle_im": oracle[1], "amplitude_error_over_S": error})
    for g, intensity in [((2, 0, 0), 0), ((1, 1, 1), 32), ((2, 2, 0), 64)]:
        assert record(Cell("F", DIAMOND), g, TAUS[2])["intensity"] == intensity
    return {"rows": sum(counts.values()), "categories": counts, "maximum_float_amplitude_error_over_S": worst}


def label(true_zero, predicted_zero):
    if true_zero:
        return "tp" if predicted_zero else "fn"
    return "fp" if predicted_zero else "tn"


def sweep(out):
    summaries = []
    keys = ("delta", "h", "k", "l", "true_zero", "relative", "direct_relative")
    with compressed_table(out/"sensitivity.csv.gz", keys) as writer:
        for delta in DELTAS:
            cell = Cell("P", MONO + (((2, 0, 0), 1+delta),))
            counts = {tau: Counter() for tau in TAUS}
            for g in reflections(5):
                row = record(cell, g, TAUS[2])
                odd = g[0] % 2
                truth = bool(odd and delta == 0)
                ratio = (delta / (2 + delta))**2 if odd else 1
                assert ratio == row["relative"]
                assert truth == (row["category"] != "allowed")
                writer.writerow(dict(delta=delta, h=g[0], k=g[1], l=g[2], true_zero=int(truth),
                                     relative=row["relative"], direct_relative=row["direct_relative"]))
                for tau, results in counts.items():
                    results["exact_" + label(truth, ratio <= tau)] += 1
                    results["float_" + label(truth, row["direct_relative"] <= tau)] += 1
            for tau, c in counts.items():
                expected_fp = 726 if delta and (delta / (2 + delta))**2 <= tau else 0
                assert c["exact_fp"] == expected_fp, (delta, tau, c)
                if delta != Q(2, 999):
                    assert all(c["exact_"+k] == c["float_"+k] for k in ("tp","tn","fp","fn"))
                summaries.append(dict(delta=delta, threshold=tau,
                                      **{m+"_"+k: c[m+"_"+k] for m in ("exact", "float")
                                         for k in ("tp", "tn", "fp", "fn")}))
    with (out/"confusion.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=summaries[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(summaries)
    return {"rows": len(DELTAS)*1330, "threshold_cases": len(summaries)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    results = dict(validation=verify(args.out), sensitivity=sweep(args.out))
    report = json.dumps(results, indent=2) + "\n"
    (args.out/"summary.json").write_text(report, encoding="utf-8")
    print(report, end="")
