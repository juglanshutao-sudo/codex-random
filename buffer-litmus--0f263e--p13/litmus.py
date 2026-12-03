#!/usr/bin/env python3
"""Compare SC and TSO, export shortest completed witnesses, and verify a replay."""
import argparse
import json
from pathlib import Path

from model import check, compile_program, explore, replay, target_values, witness as make_witness
from fences import counterexample, diagnose


def parse_json(text):
    """Keep every object unambiguous, including nested programs and register maps."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            check(key not in result, f"duplicate JSON field {key!r}")
            result[key] = value
        return result

    def invalid_constant(token):
        raise ValueError(f"invalid JSON constant {token}")

    return json.loads(text, object_pairs_hook=unique, parse_constant=invalid_constant)


def read(path):
    return parse_json(Path(path).read_text(encoding="utf8"))


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def summary(prog, search):
    return {"complete": search.complete, "states": len(search.parents),
            "outcomes": [dict(zip(prog.registers, row)) for row in sorted(search.outcomes)]}


def assignments(values):
    return ", ".join(f"{k}={v}" for k, v in values.items()) or "(no registers)"


def compare(args, prog):
    out = {m: summary(prog, explore(prog, m, args.limit)) for m in ("SC", "TSO")}
    if args.json:
        print(encode(out), end="")
    else:
        for m, result in out.items():
            status = "exhaustive" if result["complete"] else "truncated: undiscovered outcomes unknown"
            print(f"{m} | {len(result['outcomes'])} observed outcomes | {result['states']} states | {status}")
            for values in result["outcomes"]:
                print("  " + assignments(values))


def export(args, doc, prog):
    desired = parse_json(args.pick)
    target = target_values(prog, desired)
    result = explore(prog, args.model, args.limit)
    if target not in result.outcomes:
        raise ValueError("unreachable (exhaustive search)" if result.complete
                         else "unknown (state limit reached, no witness found)")
    print(encode(make_witness(doc, args.model, desired, result, target)), end="")


def show_fences(args, doc):
    report = diagnose(doc, parse_json(args.pick), args.limit, args.max_trials)
    if args.json:
        print(encode(report), end="")
        return
    print(f"TSO target {assignments(report['target'])}")
    for index, trial in enumerate(report["trials"]):
        sites = ", ".join(f"T{tid} after {offset}" for tid, offset in trial["fences"]) or "baseline"
        print(f"  {index:>3}  {sites}  |  {trial['status']}  |  {trial['states']} states")
    print(f"Verdict: {report['status']}")
    if report["best_known"] is not None:
        print(f"Fewest fences observed sufficient: {report['best_known']}")
    if report["minimum"] is not None:
        print(f"Proved minimum: {report['minimum']}")
        print(f"All placements of that size classified: {report['all_minimum_placements_known']}")
    if report["trial_limit_reached"]:
        print("Trial limit reached; some placements were not tested.")
    print("Save with --json and use replay REPORT --trial INDEX for a surviving counterexample.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    compare_parser = subs.add_parser("compare", help="enumerate both models")
    witness = subs.add_parser("witness", help="write a self-contained witness to stdout")
    fences = subs.add_parser("fences", help="find minimum additional TSO fences for an outcome")
    fences.add_argument("--max-trials", type=int, default=64, help="maximum tested placements")
    fences.add_argument("--json", action="store_true", help="include counterexamples for surviving trials")
    for command in (compare_parser, witness, fences):
        command.add_argument("program")
        command.add_argument("--limit", type=int, default=50000, help="maximum distinct states per model")
    compare_parser.add_argument("--json", action="store_true")
    witness.add_argument("model", choices=["SC", "TSO"])
    for command in (witness, fences):
        command.add_argument("--pick", required=True, help='register object, e.g. {"T0.rax":0,"T1.rax":0}')
    play = subs.add_parser("replay", help="verify and expand every step")
    play.add_argument("receipt")
    play.add_argument("--json", action="store_true")
    play.add_argument("--trial", type=int, help="replay a surviving trial by zero-based index")
    args = parser.parse_args()
    try:
        if args.command == "replay":
            receipt = read(args.receipt)
            if args.trial is not None:
                receipt = counterexample(receipt, args.trial)
            frames = replay(receipt)
            if args.json:
                print(encode(frames), end="")
            else:
                for f in frames:
                    actor = f"T{f['action'][1]} " if "action" in f else ""
                    print(f"{f['step']:>2}  {actor}{f['effect']}  |  mem {f['memory']}  FIFO {f['buffers']}")
                print("Verified final registers: " + assignments(frames[-1]["registers"]))
        else:
            doc = read(args.program)
            if args.command == "fences":
                show_fences(args, doc)
            else:
                prog = compile_program(doc)
                if args.command == "compare":
                    compare(args, prog)
                else:
                    export(args, doc, prog)
    except (OSError, ValueError, RecursionError) as e:
        parser.exit(2, f"error: {e}\n")


if __name__ == "__main__":
    main()
