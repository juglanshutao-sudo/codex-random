"""Command-line entry point. Python 3.10+ standard library."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from dimacs import parse, read_bytes


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def save(path, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False) as target:
            temporary = Path(target.name)
            target.write(data)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Solve and independently check small DIMACS CNF exercises.")
    commands = parser.add_subparsers(dest="command", required=True)
    solving = commands.add_parser("solve", help="produce a model or a subset-minimal conflict")
    solving.add_argument("formula", type=Path)
    solving.add_argument("-o", "--output", type=Path, help="save certificate as JSON (default: stdout)")
    checking = commands.add_parser("verify", help="check a certificate against its exact input bytes")
    checking.add_argument("formula", type=Path)
    checking.add_argument("certificate", type=Path)
    args = parser.parse_args(argv)
    try:
        formula = parse(read_bytes(args.formula))
        if args.command == "solve":
            from solver import solve
            cert = {"format": "clause-court/1", "sha256": formula.digest,
                    **solve(formula.variables, formula.clauses)}
            data = json.dumps(cert, indent=2) + "\n"
            if args.output is None:
                sys.stdout.write(data)
            else:
                if args.output.exists() and args.output.samefile(args.formula):
                    raise ValueError("output would overwrite the input formula")
                save(args.output, data)
        else:
            from checker import check
            cert = json.loads(read_bytes(args.certificate).decode("utf-8"),
                              object_pairs_hook=unique_keys)
            print(check(formula, cert))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
