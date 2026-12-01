"""Create the two synthetic, editable forms used by the command examples."""

import argparse
from pathlib import Path

from test_ledger import form


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir()
    form(args.directory / "one.pdf", "Ada")
    form(args.directory / "two.pdf", "Grace", font="Courier")


if __name__ == "__main__":
    main()
