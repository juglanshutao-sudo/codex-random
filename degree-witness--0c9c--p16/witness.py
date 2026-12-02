"""Generate a JSON certificate and optionally a printable evidence sheet."""
import argparse
import json
import sys
from pathlib import Path

from construct import solve
from problem import read
from sheet import render
from verify import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("-o", "--output", help="write JSON here (default: stdout)")
    parser.add_argument("--sheet", help="write an offline HTML evidence sheet")
    args = parser.parse_args()
    paths = [Path(x).resolve() for x in [args.input, args.output, args.sheet] if x]
    if len(set(paths)) != len(paths):
        raise ValueError("Input and output paths must be distinct")
    case = read(args.input)
    proof = solve(case)
    verify(case, proof)
    encoded = json.dumps(proof, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        Path(args.output).write_text(encoded, encoding="utf-8")
    else:
        sys.stdout.write(encoded)
    if args.sheet:
        Path(args.sheet).write_text(render(case, proof), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
