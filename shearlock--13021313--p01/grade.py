"""Compare reversed graded meshes to an exact rational unit-load oracle."""
import argparse
import csv
from fractions import Fraction as Q
from pathlib import Path

from beam import RULES, assemble_tip, section

SLENDERNESS = (2, 5, 10, 50, 100)
MESHES = {"uniform": (1,)*8, "fine_clamp": tuple(range(1, 9)),
          "fine_tip": tuple(range(8, 0, -1))}
CONFIG = {"length": 1, "width": 1, "young_modulus": 1, "poisson_ratio": .3,
          "shear_coefficient": 5/6, "tip_force": 1}


def rational_compliance(widths, bending, shear, rule):
    """Unit-load flexibility from exact node positions and statics; no K matrix."""
    left = Q(0)
    length = sum(widths)
    result = Q(0)
    for h in widths:
        moment = length - left - h / 2
        rigidity = bending if rule == "midpoint" else bending + shear*h*h/12
        result += h/shear + h*moment**2/rigidity
        left += h
    return result


def cases():
    for aspect in SLENDERNESS:
        _, _, bending, shear, force = section(CONFIG, aspect)
        rb, rs = Q(1, 12*aspect**3), Q(5, 6)/(2*(1+Q(3, 10))*aspect)
        continuum = 1/rs + 1/(3*rb)
        for name, weights in MESHES.items():
            rational_widths = [Q(w, sum(weights)) for w in weights]
            widths = list(map(float, rational_widths))
            for rule in RULES:
                tip, reaction, eb, es, residual, work_error = assemble_tip(
                    widths, bending, shear, force, rule)
                exact = rational_compliance(rational_widths, rb, rs, rule)
                yield dict(aspect=aspect, mesh=name, rule=rule,
                           widths_from_clamp=" ".join(map(str, rational_widths)),
                           compliance=tip/force, continuum_ratio=tip/force/float(continuum),
                           oracle_compliance=float(exact), oracle_error=abs(tip/force/float(exact)-1),
                           force_reaction=reaction[0], moment_reaction=reaction[1],
                           bending_energy=eb, shear_energy=es, free_residual=residual,
                           relative_work_error=work_error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = list(cases())
    with args.output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} graded cases; maximum relative oracle error "
          f"{max(r['oracle_error'] for r in rows):.3g}")


if __name__ == "__main__":
    main()
