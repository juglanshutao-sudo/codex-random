#!/usr/bin/env python3
"""Create a print-conditioned focus field card from a JSON setup."""
import argparse
import json
from pathlib import Path

from card import draw_card
from optics import bands, load_setup, sample_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("setup", type=Path, help="settings JSON; see examples/valley.json")
    parser.add_argument("--pdf", type=Path, required=True, help="destination PDF field card")
    args = parser.parse_args()
    if args.pdf.resolve() == args.setup.resolve():
        parser.error("choose different input and PDF paths")
    try:
        setup = load_setup(json.loads(args.setup.read_text(encoding="utf-8")))
        rows = bands(setup)
        draw_card(str(args.pdf), setup, rows)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"focus: {exc}\n")
    print(json.dumps(sample_report(setup, rows), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
