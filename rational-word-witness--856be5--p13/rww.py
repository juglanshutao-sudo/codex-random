#!/usr/bin/env python3
"""Public command line for rational series equivalence, evaluation and proof replay."""
import argparse
import json
import sys

from model import DEFAULT_WORK, MAX_WORK, MODEL_BYTES, PROOF_BYTES, Limited, Meter, Pair, load_json, require


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, explanation in (("compare", "emit a closure certificate or shortest witness"),
                              ("evaluate", "evaluate a JSON token list on both models"),
                              ("verify", "check an existing comparison result"),
                              ("trim", "project away states outside every nonzero-weight path"),
                              ("verify-trim", "verify a source-to-projection package")):
        command = commands.add_parser(name, help=explanation)
        command.add_argument("model", help="path to a JSON model pair")
        command.add_argument("--work", default=DEFAULT_WORK, type=int, help="scalar work budget")
        if name == "evaluate":
            command.add_argument("word", help='JSON token list, for example ["open","tick"]')
        if name == "trim":
            command.add_argument("--model-only", action="store_true", help="emit the projected pair for comparison")
        if name in ("verify", "verify-trim"):
            command.add_argument("proof", help="path to the proof or trim package")
    args = parser.parse_args(argv)
    status_for_error = "invalid_input"
    try:
        require(1 <= args.work <= MAX_WORK, f"--work must be in 1..{MAX_WORK}")
        meter = Meter(args.work)
        pair = Pair(load_json(args.model, MODEL_BYTES))
        if args.command == "compare":
            from compare import compare
            result = compare(pair, meter)
        elif args.command == "evaluate":
            word = pair.word(json.loads(args.word))
            result = dict(status="evaluated", word=word, **pair.evaluation(word, meter))
        elif args.command == "trim":
            from trim import trim_package
            package = trim_package(pair, meter)
            result = package["model"] if args.model_only else package
        elif args.command == "verify-trim":
            from verify import verify_trim
            status_for_error = "invalid_proof"
            result = verify_trim(pair, load_json(args.proof, PROOF_BYTES), meter)
        else:
            from verify import verify
            status_for_error = "invalid_proof"
            result = verify(pair, load_json(args.proof, PROOF_BYTES), meter)
        payload = json.dumps(result, ensure_ascii=True, separators=(",", ":"))
        if args.command == "compare" and len(payload) + 1 > PROOF_BYTES:
            raise Limited("proof size budget exceeded")
        print(payload)
        return 0
    except Limited as error:
        print(json.dumps({"status": "inconclusive", "reason": str(error)}))
        return 3
    except (ValueError, OSError, RecursionError) as error:
        print(json.dumps({"status": status_for_error, "reason": str(error)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
