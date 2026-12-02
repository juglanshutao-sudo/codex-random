"""Compare equal calibration budgets and stress printed table digit resolution."""
import csv
from decimal import Decimal
from itertools import product
import math
import statistics
import sys

from arc import DATA, DEFAULT, fit, load_table, predict


def least_squares_beta(temperatures, resistances):
    x = list(map(math.log, resistances))
    y = [1 / (t + 273.15) for t in temperatures]
    mx, my = statistics.mean(x), statistics.mean(y)
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx)**2 for a in x)
    return my - slope * mx, slope, 0.


def half_step(token):
    in_kohm = token.endswith("K")
    number = Decimal(token.removesuffix("K"))
    unit = Decimal(10) ** number.as_tuple().exponent
    return float(unit * (1000 if in_kohm else 1) / 2)


def study():
    table = load_table(DATA)
    with DATA.open() as source:
        resolution = {int(row["temp_c"]): half_step(row["printed_resistance"])
                      for row in csv.DictReader(source)}
    holdout = sorted(table.keys() - {t for layout in DEFAULT for t in layout})
    for layout in DEFAULT:
        for method, fitter in (("beta_lsq3", least_squares_beta), ("sh3", fit)):
            nominal = fitter(layout, [table[t] for t in layout])
            alternatives = [fitter(layout, [table[t] + s * resolution[t] for t, s in zip(layout, signs)])
                            for signs in product((-1, 1), repeat=3)]
            for t in holdout:
                perturbed = [predict(coeffs, table[t] + sign * resolution[t]) - t
                             for coeffs in alternatives for sign in (-1, 1)]
                yield dict(layout="/".join(map(str, layout)), model=method, temp_c=t,
                           nominal_error=predict(nominal, table[t]) - t,
                           corner_min=min(perturbed), corner_max=max(perturbed))


if __name__ == "__main__":
    rows = list(study())
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
