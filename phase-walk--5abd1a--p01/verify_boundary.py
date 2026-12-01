"""Independent geometric-sum check and coverage checks for V3 saved risk tables."""
import argparse
import cmath
import csv
import math
from pathlib import Path


def analytic_rmse(budget, detuning, phase):
    size = 512
    width = size // budget
    initial = cmath.exp(1j * math.tau * phase)
    frequency = budget + detuning

    def average(cycles, count):
        if cycles % 1 == 0:
            return 1.0
        z = cmath.exp(1j * math.tau * cycles)
        return (1 - z**count) / (count * (1 - z))

    truth = (initial * average(frequency / size, size)).imag
    step_mean = average(detuning / budget, budget)
    estimates = [(initial * cmath.exp(1j * math.tau * frequency * r / size) * step_mean).imag
                 for r in range(width)]
    return math.sqrt(sum((x-truth)**2 for x in estimates) / width)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with (args.directory / "detuning.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 10773
    errors = [abs(analytic_rmse(int(r["budget"]), float(r["detuning"]), float(r["phase"]))
                  - float(r["systematic"])) for r in rows if float(r["jitter"]) == 0]
    maximum = max(errors)
    assert maximum < 1e-11, maximum
    with (args.directory / "crossings.csv").open() as f:
        crossings = list(csv.DictReader(f))
    assert len(crossings) == 42
    for r in crossings:
        assert float(r["outer_d"]) - float(r["inner_d"]) == int(r["direction"]) / 128
        assert float(r["inner_ratio"]) > 1 >= float(r["outer_ratio"])
    with (args.directory / "fixed_fields.csv").open() as f:
        fixed = list(csv.DictReader(f))
    assert len(fixed) == 21
    for i in range(0, len(fixed), 3):
        group = fixed[i:i + 3]
        assert [int(row["sample_budget"]) for row in group] == [16, 32, 64]
        assert len({row["truth"] for row in group}) == 1
    print(f"{len(errors)} analytic comparisons, max discrepancy {maximum:.3g}; "
          f"{len(crossings)} brackets, {len(fixed)} fixed-field rows verified.")


if __name__ == "__main__":
    main()
