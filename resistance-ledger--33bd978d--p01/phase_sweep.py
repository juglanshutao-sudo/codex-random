"""Translate a thin insulating slab through one cell in 64 deterministic steps."""
import argparse
from pathlib import Path

from experiment import table
from ledger import Case, analyze


def sweep(widths=(1/16, 1/8, 1/4, 1/2, 3/4, 1, 1.5, 2)):
    n = 16
    cells = tuple(i/n for i in range(n+1))
    rows = []
    for width in widths:
        for j in range(64):
            phase = j/64
            a = .5 + phase/n
            b = a + width/n
            case = Case(f"translation-{width}-{j}", cells, (0, a, b, 1),
                        (1, .001, 1), (1, 0))
            midpoint = analyze(case, "harmonic").row
            segmented = analyze(case, "segments").row
            tags = sum(a <= x < b for x in case.centers)
            ratio = (1 + 999*width/n)/(1 + 999*tags/n)
            rows.append(dict(width_in_cells=width, phase=phase, tagged_cells=tags,
                             q_ratio_midpoint=midpoint["flux_ratio"],
                             q_ratio_segment=segmented["flux_ratio"], q_ratio_projection=ratio,
                             center_error_midpoint=midpoint["center_error"]))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = sweep()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    table(args.out, rows)
    model_err = max(abs(r["q_ratio_projection"]-r["q_ratio_midpoint"]) for r in rows)
    geometry_err = max(abs(r["q_ratio_segment"]-1) for r in rows)
    print(f"{len(rows)} translations; maximum projection discrepancy {model_err:.4g}, "
          f"maximum segmented flux discrepancy {geometry_err:.4g}")
    return int(max(model_err, geometry_err) > 1e-8)


if __name__ == "__main__":
    raise SystemExit(main())
