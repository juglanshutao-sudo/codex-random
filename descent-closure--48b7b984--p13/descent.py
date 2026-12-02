"""Inspect size-change termination of guarded natural-number tail calls."""
import argparse
import json
import sys

from certificate import analyze, path
from language import InputError, load_json, require, simulate, validate
from verify import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for key, help_text in [("analyze","compute a size-change certificate"),
                           ("verify","independently replay a certificate"),
                           ("explain","expand a table row into its call path"),
                           ("run","trace one bounded execution")]:
        command = sub.add_parser(key, help=help_text)
        command.add_argument("program", help="JSON program file")
        if key == "analyze":
            command.add_argument("--budget", type=int, default=256, help="maximum distinct matrices")
        if key in ("verify", "explain"):
            command.add_argument("certificate", help="analysis JSON")
        if key == "explain":
            command.add_argument("node", type=int, help="zero-based table row")
        if key == "run":
            command.add_argument("entry", help="function name")
            command.add_argument("--args", default="[]", help="JSON array of natural numbers")
            command.add_argument("--choices", default="[]", help="values for successive any expressions")
            command.add_argument("--steps", type=int, default=100, help="maximum rules to execute")
    args = parser.parse_args()
    try:
        program = load_json(args.program, 512 * 1024)
        functions = validate(program)
        if args.cmd == "analyze":
            result = analyze(program, functions, args.budget)
        elif args.cmd == "run":
            result = simulate(functions, args.entry, json.loads(args.args), json.loads(args.choices),
                              args.steps)
        else:
            cert = load_json(args.certificate, 8 * 1024 * 1024)
            result = verify(program, functions, cert)
            if args.cmd == "explain":
                require(0 <= args.node < len(cert["table"]), "node outside table")
                row = cert["table"][args.node]
                result = {"node":args.node,"path":path(cert["table"],args.node),
                          "source_params":functions[row["source"]]["params"],
                          "target_params":functions[row["target"]]["params"],"matrix":row}
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 0
    except (InputError, ValueError, OSError, RecursionError) as error:
        print(json.dumps({"status":"invalid-input","error":str(error)}, ensure_ascii=False),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
