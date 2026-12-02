"""Cover Clause command-line entry point."""
import argparse
import json
import sys
from tempfile import NamedTemporaryFile
from pathlib import Path

from checker import matches, verify
from problem import normalize, read, render



def save_proof(proof, destination, source):
    target = Path(destination).resolve()
    if target.exists() and target.samefile(source):
        raise ValueError("proof destination must differ from input")
    pending = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                prefix=".cover-clause-", delete=False) as stream:
            pending = Path(stream.name)
            json.dump(proof, stream, indent=2)
            stream.write("\n")
        pending.replace(target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def report(proof):
    p = proof["problem"]
    chart = proof["chart"]
    print(f"Minimum cost {proof['optimum']}  |  {proof['count']} optimal cover(s)")
    for k, cubes in enumerate(proof["witnesses"], 1):
        print(f"  W{k}  {render(cubes, p['variables'])}   {json.dumps(cubes)}")
    print("\nPrime chart   (* sole prime covering a minterm)")
    print("cube  cost  " + " ".join(f"{r:>2}" for r in p["on"]))
    for row in chart:
        cells = []
        for r in p["on"]:
            marks = sum(r in other["on"] for other in chart)
            cells.append(" *" if r in row["on"] and marks == 1 else
                         " x" if r in row["on"] else " .")
        print(f"{row['cube']:<4}  {row['cost']:>4}  " + " ".join(cells))
    print("\nrow  " + " ".join(p["variables"]) + "   spec  " +
          "  ".join(f"W{k + 1}" for k in range(len(proof["witnesses"]))))
    rows = [matches(p, cubes) for cubes in proof["witnesses"]]
    for alternatives in zip(*rows):
        r, bits, spec, _ = alternatives[0]
        values = "   ".join(str(row[3]) for row in alternatives)
        print(f"{r:>3}  {' '.join(bits)}    {'DC' if spec is None else spec!s:>2}   {values}")
    print(f"\nCertificate uses {len(proof['states'])} suffix states.")


def main():
    parser = argparse.ArgumentParser(description="Find and certify exact two-level SOP covers.")
    commands = parser.add_subparsers(dest="action", required=True)
    solve = commands.add_parser("solve", help="print a chart, witnesses and truth table")
    solve.add_argument("problem")
    solve.add_argument("--proof", metavar="FILE", help="save a replayable JSON certificate")
    check = commands.add_parser("check", help="verify a certificate against the supplied problem")
    check.add_argument("problem")
    check.add_argument("certificate")
    profile = commands.add_parser("profile", help="count each prime across every optimal cover")
    profile.add_argument("problem")
    profile.add_argument("certificate", nargs="?", help="replay an existing proof (default: solve)")
    compare = commands.add_parser("compare", help="check a proposed SOP on all care rows")
    compare.add_argument("problem")
    compare.add_argument("cubes", help='JSON array of cubes, e.g. \'["0-","-1"]\'')
    args = parser.parse_args()
    try:
        p = normalize(read(args.problem))
        if args.action == "check":
            proof = read(args.certificate)
            best, count = verify(p, proof)
            print(f"Verified cost {best}, {count} optimal cover(s), "
                  f"{len(proof['states'])} proof states, {2**len(p['variables'])} assignments.")
        elif args.action == "profile":
            from participation import participation
            if args.certificate:
                proof = read(args.certificate)
            else:
                from solver import solve as minimize
                proof = minimize(p)
            rows = participation(p, proof)
            total = proof["count"]
            print(f"{total} optimal cover(s) at cost {proof['optimum']}")
            print("cube  in optima  role           exclusive ON rows")
            for row in rows:
                ratio = f"{row['uses']}/{total}"
                exclusive = ", ".join(map(str, row["exclusive_rows"])) or "—"
                print(f"{row['cube']:<4}  {ratio:>9}  {row['role']:<13}  {exclusive}")
            if not rows:
                print("(no primes; the empty cover is optimal)")
        elif args.action == "compare":
            cubes = json.loads(args.cubes)
            rows = list(matches(p, cubes))
            for r, bits, expected, got in rows:
                if expected is not None and got != expected:
                    print(f"Counterexample at minterm {r} ({bits}): expected {expected}, got {got}.")
                    return 1
            print(f"Equivalent on {sum(row[2] is not None for row in rows)} care rows "
                  f"({len(p['dc'])} don't-care rows).")
        else:
            from solver import solve as minimize
            proof = minimize(p)
            verify(p, proof)
            if args.proof:
                save_proof(proof, args.proof, args.problem)
            report(proof)
    except (ValueError, OSError, RecursionError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
