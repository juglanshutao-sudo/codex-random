"""Exact modular decomposition and labelled replay for small simple graphs."""
import argparse
import json
import sys
from pathlib import Path
from canopy_core import FORMAT, Graph, InputError, expand, verify
from impact import apply_report, compare


def read(path):
    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise InputError(f"duplicate JSON field {key!r}")
            result[key] = value
        return result

    try:
        data = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
        return json.loads(data, object_pairs_hook=unique_fields)
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise InputError(f"{path}: {exc}") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name, help_text in [
        ("decompose", "save the strong-module tree with its quotient edges"),
        ("query", "explain membership, strength or an external splitter"),
        ("expand", "recover a graph from a validated certificate"),
        ("verify", "check every labelled vertex pair against a certificate"),
        ("impact", "explain every edge and strong-module change between two graphs or trees"),
        ("apply", "verify and apply a saved impact report, optionally in reverse"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("file", help="graph JSON (certificate for expand); - reads stdin")
        if name == "query":
            command.add_argument("members", nargs="+", help="candidate vertex labels")
        if name == "decompose":
            command.add_argument("--solver", choices=["structural", "exact"], default="structural",
                                 help="Gallai recursion (up to 128) or exhaustive reference (up to 16)")
        if name == "impact":
            command.add_argument("after", help="updated graph or certificate JSON")
        if name == "apply":
            command.add_argument("report", help="saved impact report JSON")
            command.add_argument("--reverse", action="store_true", help="recover the old graph")
        if name == "verify":
            command.add_argument("certificate", help="saved decomposition JSON")
    args = parser.parse_args(argv)
    try:
        obj = read(args.file)
        if args.action in ("impact", "apply"):
            second = args.after if args.action == "impact" else args.report
            if args.file == second == "-":
                raise InputError("only one input may read stdin")
            other = read(second)
            result = compare(obj, other) if args.action == "impact" else apply_report(obj, other, args.reverse)
        elif args.action == "expand":
            result = expand(obj)
        else:
            graph = Graph(obj)
            if args.action == "decompose":
                result = graph.decompose(args.solver)
            elif args.action == "query":
                result = graph.query(args.members)
            else:
                if args.file == args.certificate == "-":
                    raise InputError("only one input may read stdin")
                result = verify(graph, read(args.certificate))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1 if result.get("matches") is False else 0
    except InputError as exc:
        print(f"canopy: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
