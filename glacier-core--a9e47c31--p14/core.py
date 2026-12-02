"""Entry point for the glacier-core educational column model."""
import argparse
import csv
import shutil
import sys
import tempfile
from dataclasses import astuple, fields
from pathlib import Path

from firn import read_history, sample, simulate


def write_rows(stream, rows):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(f.name for f in fields(rows[0]))
    writer.writerows(astuple(row) for row in rows)


def export(folder, history, budgets, layers):
    from plot_core import render
    if folder.exists():
        raise ValueError(f"output already exists: {folder} (choose a new directory)")
    folder.parent.mkdir(parents=True, exist_ok=True)
    staged = Path(tempfile.mkdtemp(dir=folder.parent, prefix=".glacier-"))
    try:
        for name, records in [("age-depth.csv", layers), ("annual-budget.csv", budgets)]:
            with (staged/name).open("w", newline="", encoding="utf-8") as stream:
                write_rows(stream, records)
        render(staged/"profile.svg", history, layers)
        staged.rename(folder)
    finally:
        if staged.exists():
            shutil.rmtree(staged)


def main():
    parser = argparse.ArgumentParser(description="Model a dry, mass-conserving annual firn column.")
    commands = parser.add_subparsers(required=True, dest="command")
    run = commands.add_parser("run", help="export an age–depth log, annual budgets and profile figure")
    run.add_argument("history", type=Path, help="annual forcing CSV (oldest year first)")
    run.add_argument("--out", type=Path, required=True, help="new output directory")
    query = commands.add_parser("sample", help="print the layers and masses in a depth interval as CSV")
    query.add_argument("history", type=Path)
    query.add_argument("top", type=float, help="upper depth (metres)")
    query.add_argument("base", type=float, help="lower depth (metres)")
    args = parser.parse_args()
    try:
        history = read_history(args.history)
        budgets, layers = simulate(history)
        if args.command == "sample":
            write_rows(sys.stdout, sample(layers, args.top, args.base))
        else:
            export(args.out, history, budgets, layers)
            print(f"{len(history)} years, {len(layers)} layers, {layers[-1].base_m:.4f} m, "
                  f"{budgets[-1].column_mass_kg_m2:g} kg/m² → {args.out}")
    except (ValueError, OSError, csv.Error, ImportError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
