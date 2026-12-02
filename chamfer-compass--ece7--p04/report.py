"""Tabulate uncertainty, flips and calibration from saved study rows."""
import argparse
import json
from pathlib import Path

from metric import MASKS


def report(path):
    rows = json.loads((path / "summary.json").read_text(encoding="utf-8"))
    print("Triad scenes pooled; exact ties excluded, source cells included.")
    print("mask     eligible   certified   switches   added ties   unstable (%)")
    for name in MASKS:
        triads = [r for r in rows if r["geometry"] == "triad" and r["mask"] == name]
        n, certified, switched, tied = (
            sum(r[key] for r in triads)
            for key in ("unique_with_competitor", "certified", "switches", "added_ties")
        )
        rate = f"{100*(switched+tied)/n:.3f}" if n else "n/a"
        print(f"{name:7}{n:10}{certified:12}{switched:11}{tied:13}{rate:>15}")
    print("\nAll scenes")
    for key in ("path_mismatches", "bound_violations", "certified_errors"):
        print(f"{key} = {sum(r[key] for r in rows)}")
    print(f"pixel-mask pairs = {sum(r['width']*r['height'] for r in rows)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    report(parser.parse_args().data)
