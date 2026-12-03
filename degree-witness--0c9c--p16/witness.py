"""Generate a JSON certificate and optionally a printable evidence sheet."""
import argparse
import json
import sys
from itertools import combinations
from tempfile import NamedTemporaryFile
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
    if any(a == b or (a.exists() and b.exists() and a.samefile(b)) for a, b in combinations(paths, 2)):
        raise ValueError("Input and output paths must be distinct")
    case = read(args.input)
    proof = solve(case)
    verify(case, proof)
    encoded = json.dumps(proof, indent=2, ensure_ascii=False) + "\n"
    outputs = {}
    if args.output:
        outputs[Path(args.output).resolve()] = encoded
    if args.sheet:
        outputs[Path(args.sheet).resolve()] = render(case, proof)
    # Prepare both complete files before publishing either. Replacing by pathname
    # preserves other hard links to an old output inode.
    staged = {}
    try:
        for path, data in outputs.items():
            if path.exists() and not path.is_file():
                raise ValueError(f"Expected a regular output file at {path}")
            with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
                staged[path] = Path(f.name)
                f.write(data)
        for path, temp in staged.items():
            temp.replace(path)
    finally:
        for temp in staged.values():
            temp.unlink(missing_ok=True)
    if not args.output:
        sys.stdout.write(encoded)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
