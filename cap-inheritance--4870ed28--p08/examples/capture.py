"""Rebuild two comparison inputs from the installed ncurses DEC profiles."""
import argparse
import os
from pathlib import Path
import subprocess


def capture(directory):
    directory.mkdir(parents=True, exist_ok=True)
    text = []
    for term in ["vt100", "vt102"]:
        data = subprocess.check_output(["infocmp", "-x", "-1", "-T", term],
                                       env={**os.environ, "LC_ALL": "C"}, text=True)
        text.extend(line for line in data.splitlines() if not line.startswith("#"))
    for side, target in [("before", "vt100"), ("after", "vt102")]:
        entry = ["ci-station|ci-desk|DEC workstation migration fixture,",
                 f"\tuse={target},",
                 "ci-locked|station with line editing disabled,",
                 "\tdch1@, dl1@, il1@, rmir@, smir@, use=ci-station,"]
        (directory / f"{side}.ti").write_text("\n".join(text + entry) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    capture(parser.parse_args().directory)
