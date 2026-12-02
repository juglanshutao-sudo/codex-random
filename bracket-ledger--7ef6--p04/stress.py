"""Post-review paired sensitivity study over multiplicity, asymmetry and requested width."""
import csv
import io
from fractions import Fraction
from pathlib import Path
from statistics import median
from ledger import solve


def run():
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["power", "root", "tolerance", "bisection_calls", "hybrid_calls", "saved", "bisection_status", "hybrid_status"])
    by_power = {}
    for power in (1, 3, 5, 7, 9):
        savings = []
        for numerator in (1, 2, 3, 5, 8, 10, 13, 16, 18):
            root = Fraction(numerator, 19)
            def fn(x):
                return float((Fraction.from_float(x) - root) ** power)
            for tol in (1e-4, 1e-8, 1e-12):
                pair = [solve(fn, 0, 1, method=m, tolerance=tol) for m in ("bisection", "hybrid")]
                for result in pair:
                    assert result["status"] in {"width", "exact"}
                    for event in result["trace"]:
                        box = event["bracket"]
                        if box:
                            assert Fraction(box["lo"]) <= root <= Fraction(box["hi"])
                plain, hybrid = pair
                saving = plain["calls"] - hybrid["calls"]
                savings.append(saving)
                writer.writerow([power, root, tol, plain["calls"], hybrid["calls"], saving, plain["status"], hybrid["status"]])
        by_power[power] = median(savings)
    return output.getvalue(), by_power


if __name__ == "__main__":
    print(run()[0], end="")
