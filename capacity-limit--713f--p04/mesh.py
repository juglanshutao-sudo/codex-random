"""Cross-check the heat duty by integrating a chain of counterflow cells."""
import argparse
import csv
import math
from decimal import Decimal as D, localcontext
from pathlib import Path

from capacity import evaluate, reference, validate


CASES = (
    ("zero_transfer", 0., .5),
    ("isothermal_side", 10., 0.),
    ("unequal_capacities", 3., .35),
    ("small_ratio", 1., 1e-18),
    ("primary_worst_direct", .3, 1.-2.**-52),
    ("last_float", .3, math.nextafter(1., 0.)),
    ("exact_equality", .3, 1.),
)
LEVELS = (16, 64, 256, 1024)


def cell_effectiveness(ntu, cr, cells):
    """Propagate the unit inlet temperature gap with cell midpoint fluxes."""
    validate(ntu, cr)
    if cells < 1:
        raise ValueError("至少需要一个控制体")
    h = ntu/cells
    d = 1-cr
    if h*d > 2:
        raise ValueError("单元传热步幅过大，须增加控制体数量")
    unit_flux = h/(1 + .5*h*d)

    def fluxes():
        gap = 1.
        for _ in range(cells):
            heat = unit_flux*gap
            yield heat
            gap -= d*heat

    total = math.fsum(fluxes())
    return total/(1+cr*total)


def run():
    for name, n, c in CASES:
        exact = reference(n, c)
        methods = evaluate(n, c)
        for cells in LEVELS:
            mesh = cell_effectiveness(n, c, cells)
            with localcontext() as ctx:
                ctx.prec = 80
                error = abs(D.from_float(mesh)-exact)
            yield dict(case=name, ntu=n, cr_hex=c.hex(), cells=cells, mesh_epsilon=mesh,
                       abs_error=f"{error:.16E}", direct_minus_mesh=methods["direct"]-mesh,
                       stable_minus_mesh=methods["stable"]-mesh)


def main():
    parser = argparse.ArgumentParser(description="分段热平衡独立检验")
    parser.add_argument("--out", type=Path, required=True, help="CSV 路径")
    args = parser.parse_args()
    rows = list(run())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        if row["cells"] == LEVELS[-1]:
            print(f'{row["case"]:24s}   ε={row["mesh_epsilon"]:.15f}   |error|={row["abs_error"]}')


if __name__ == "__main__":
    main()
