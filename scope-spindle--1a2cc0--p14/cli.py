"""Locate names in an expanded first-order macro program."""
import argparse
import json
from pathlib import Path
import sys

from reader import MAX_CHARS
from spindle import run


def display(result):
    label = result["mode"]
    if "error" in result:
        err = result["error"]
        print(f"{label} | {err['code']} at {err['at']} | {err['message']}")
    else:
        print(f"{label} | value {result['value']}")
    for call in result["calls"]:
        definition = result["definitions"][call["macro"]]
        print(f"  {call['id']}  {call['name']} at {call['at']} -> {call['macro']} at {definition['at']}")
    for ref in result["references"]:
        binding = result["bindings"][ref["binding"]]
        path = " > ".join(ref["via"]) or "direct"
        print(f"  {ref['name']} at {ref['at']} [{ref['origin']}, {path}]"
              f" -> {ref['binding']} {binding['name']} at {binding['at']} [{binding['origin']}]")
    if "error" in result and result["error"].get("calls"):
        print("  while expanding " + " > ".join(result["error"]["calls"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="UTF-8 source file, or - for stdin")
    parser.add_argument("--mode", choices=["hygienic", "naive", "compare"], default="compare")
    parser.add_argument("--json", action="store_true", help="include the executable core tree and lexical tables")
    parser.add_argument("--budget", type=int, default=4096, help="maximum expanded expression visits per mode")
    args = parser.parse_args(argv)
    if not 1 <= args.budget <= 20000:
        parser.error("budget must be within 1..20000")
    try:
        if args.source == "-":
            source = sys.stdin.read(MAX_CHARS + 1)
        else:
            with Path(args.source).open(encoding="utf-8") as stream:
                source = stream.read(MAX_CHARS + 1)
    except (OSError, UnicodeError) as err:
        parser.exit(2, f"scope-spindle: {err}\n")
    modes = ("hygienic", "naive") if args.mode == "compare" else (args.mode,)
    results = [run(source, m, args.budget) for m in modes]
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for result in results:
            display(result)
    return 2 if "error" in results[0] else 0


if __name__ == "__main__":
    sys.exit(main())
