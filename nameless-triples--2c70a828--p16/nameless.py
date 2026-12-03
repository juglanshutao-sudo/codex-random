"""Compare or canonically label restricted N-Triples documents."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from graphcanon import canonicalize, mapped_triple
from nt_subset import parse

PROFILE = "nameless-nt/1"


def analyze(path, budget, prune=True):
    try:
        with Path(path).open(encoding="utf-8") as stream:
            rows = parse(stream)
    except (ValueError, OSError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    result = canonicalize(rows, budget, prune)
    result.update(profile=PROFILE, triples=len(rows), statements=sum(map(len, rows.values())))
    if result["status"] == "complete":
        lines = result.pop("lines")
        canonical = "".join(line + "\n" for line in lines)
        result["canonical"] = canonical
        result["sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        source = {" ".join(mapped_triple(t, result["mapping"])) + " .": nums
                  for t, nums in rows.items()}
        result["source_lines"] = [source[line] for line in lines]
    return result


def compare(left, right):
    result = {"profile": PROFILE, "left": left, "right": right}
    if "canonical" not in left or "canonical" not in right:
        return {**result, "status": "undecided"}
    if left["canonical"] != right["canonical"]:
        return {**result, "status": "different"}
    inverse = {target: node for node, target in right["mapping"].items()}
    witness = {node: inverse[target] for node, target in left["mapping"].items()}
    return {**result, "status": "equivalent", "left_to_right": witness}


def write_result(path, text):
    if path is None:
        sys.stdout.buffer.write(text.encode("utf-8"))
        return
    target = Path(path)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(text.encode("utf-8"))
        tmp.replace(target)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    canon = commands.add_parser("canon", help="emit a canonical certificate or NT text")
    canon.add_argument("input")
    canon.add_argument("--format", choices=["json", "nt"], default="json")
    pair = commands.add_parser("compare", help="compare two graphs and report a witness")
    pair.add_argument("left")
    pair.add_argument("right")
    for cmd in (canon, pair):
        cmd.add_argument("--exhaustive", action="store_true", help="visit all symmetry-equivalent branches")
        cmd.add_argument("--budget", type=int, default=10000,
                         help="maximum search partitions per input, including the root")
        cmd.add_argument("-o", "--output", help="atomically replace this file with the result")
    args = parser.parse_args(argv)
    if args.budget < 0:
        parser.error("--budget must be nonnegative")
    try:
        paths = [args.input] if args.command == "canon" else [args.left, args.right]
        if args.output:
            dest = Path(args.output).resolve()
            if any(Path(p).resolve() == dest for p in paths):
                raise ValueError("output must be separate from input")
        if args.command == "canon":
            result = analyze(args.input, args.budget, not args.exhaustive)
        else:
            result = compare(analyze(args.left, args.budget, not args.exhaustive),
                             analyze(args.right, args.budget, not args.exhaustive))
        if getattr(args, "format", None) == "nt":
            if result["status"] == "undecided":
                print("undecided: budget exhausted; no canonical text available", file=sys.stderr)
                return 3
            text = result["canonical"]
        else:
            text = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        write_result(args.output, text)
        return {"undecided": 3, "different": 1}.get(result["status"], 0)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
