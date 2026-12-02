"""Regenerate six data files in a new directory; print the preregistered verdict."""
import argparse
import json
from pathlib import Path
import platform

from diagnostics import extended_rows, full_rows, oracle_rows, stall_rows
from saddle import sweep, write_csv


def primary(rows):
    by_chart = {r['chart']: r for r in rows if r['gap_rad']==1e-14
                and r['step']==1/256 and r['event']=='hermite'}
    ordinary, centered = by_chart["angle"]["rel_error"], by_chart["gap"]["rel_error"]
    if ordinary is None or centered is None:
        result = "insufficient evidence"
        ratio = None
    else:
        result = ("supported in registered cell" if centered <= 1e-7 and ordinary >= 100*centered
                  else "refuted in registered cell")
        ratio = ordinary/centered if centered else None
    return {"data_version": 1, "primary_gap_rad": 1e-14, "primary_step": 1/256,
            "angle_hermite_rel_error": ordinary, "gap_hermite_rel_error": centered,
            "error_ratio": ratio, "verdict": result,
            "trajectories": len(rows)//2, "observations": len(rows),
            "censored_trajectories": sum(r["status"]!="crossed" for r in rows if r["event"]=="hermite")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new, non-existing directory")
    args = parser.parse_args()
    try:
        args.output.mkdir(parents=True)
    except FileExistsError:
        parser.error("output directory already exists; choose a fresh directory")
    grid = list(sweep())
    for name, rows in (("sweep", grid), ("stall", stall_rows()), ("extended", extended_rows()),
                       ("oracle", oracle_rows()), ("full", full_rows())):
        with (args.output/f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
            write_csv(rows, stream)
    summary = json.dumps(primary(grid), indent=2, allow_nan=False)
    (args.output/"primary.json").write_text(summary+"\n", encoding="utf-8")
    print(summary)
    print(f"Python {platform.python_version()}; {platform.machine()}; {platform.libc_ver()}")


if __name__ == "__main__":
    main()
