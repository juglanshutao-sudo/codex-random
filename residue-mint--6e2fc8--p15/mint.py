"""Build an Apéry certificate and answer exact additive membership questions."""
import argparse
from collections import Counter
import heapq
import json
import math
from pathlib import Path

from gaps import GapIndex
from certificate import checked, FORMAT, load, MAX_RESIDUES, save


def build(coins):
    if not coins or any(type(c) is not int or c <= 0 for c in coins):
        raise ValueError("supply at least one strictly positive integer denomination")
    coins = sorted(set(coins))
    scale = math.gcd(*coins)
    weights = [c // scale for c in coins]
    m = weights[0]
    if m > MAX_RESIDUES:
        raise ValueError(f"normalized minimum {m} exceeds {MAX_RESIDUES} residues")
    labels = [None] * m
    parents = [None] * m
    labels[0] = 0
    queue = [(0, 0)]
    while queue:
        v, r = heapq.heappop(queue)
        if v != labels[r]:
            continue
        for w in weights[1:]:
            s = (r+w) % m
            candidate = v+w
            if labels[s] is None or candidate < labels[s]:
                labels[s] = candidate
                parents[s] = w
                heapq.heappush(queue, (candidate, s))
    return dict(format=FORMAT, coins=coins, gcd=scale, modulus=m, minima=labels, parent_coin=parents)


def summary(cert):
    labels, m, scale = cert["minima"], cert["modulus"], cert["gcd"]
    f = max(labels) - m
    g = sum(v // m for v in labels)
    return {"gcd": scale, "normalized_modulus": m,
            "normalized": {"frobenius": f, "conductor": f+1, "genus": g},
            "ambient": {"cofinite": scale == 1, "frobenius": f if scale == 1 else None,
                        "conductor": f+1 if scale == 1 else None, "genus": g if scale == 1 else None}}


def query(cert, target):
    scale, m = cert["gcd"], cert["modulus"]
    answer = {"target": target, "member": False}
    if target < 0:
        return dict(answer, reason="negative")
    if target % scale:
        return dict(answer, reason="off-lattice", gcd=scale, remainder=target % scale)
    x = target // scale
    r = x % m
    threshold = cert["minima"][r]
    answer.update(residue=r, normalized_target=x, normalized_threshold=threshold)
    if x < threshold:
        return dict(answer, reason="below-residue-minimum")
    counts = Counter()
    extra = (x-threshold) // m
    if extra:
        counts[m*scale] = extra
    while r:
        coin = cert["parent_coin"][r]
        counts[coin*scale] += 1
        r = (r-coin) % m
    return dict(answer, member=True, terms=sorted(counts.items()))


def human_answer(a):
    n = a["target"]
    if a["member"]:
        terms = " + ".join(f"{c} × {k}" for c, k in a["terms"]) or "0 (empty sum)"
        return f"{n}  YES  {terms}"
    if a["reason"] == "off-lattice":
        return f"{n}  NO   remainder {a['remainder']} modulo gcd {a['gcd']}"
    if a["reason"] == "negative":
        return f"{n}  NO   negative target"
    return (f"{n}  NO   normalized target {a['normalized_target']} below minimum "
            f"{a['normalized_threshold']} in residue {a['residue']}")


def residue_rows(cert):
    """All row values are in units of the normalized semigroup."""
    m = cert["modulus"]
    for r, (v, w) in enumerate(zip(cert["minima"], cert["parent_coin"])):
        count = v // m
        yield {"residue": r, "minimum": v, "parent_coin": w,
               "predecessor": None if w is None else (r-w) % m,
               "gaps": {"first": r if count else None,
                        "last": v-m if count else None, "step": m, "count": count}}


def human_summary(cert, table):
    s = summary(cert)
    norm = s["normalized"]
    print("Denominations", *cert["coins"])
    print(f"Divide by gcd {s['gcd']}. Normalized residue modulus {s['normalized_modulus']}.")
    print(f"Normalized Frobenius {norm['frobenius']} | conductor {norm['conductor']} | genus {norm['genus']}")
    if s["ambient"]["cofinite"]:
        print("Original units coincide with normalized units.")
    else:
        print("Original nonnegative integers have infinitely many gaps and no finite conductor or Frobenius.")
        print(f"Every multiple of {s['gcd']} from {s['gcd']*norm['conductor']} onward is representable.")
    if table:
        print("residue   minimum   predecessor + weight   normalized gaps (step = modulus)")
        for row in residue_rows(cert):
            p, w, gaps = row["predecessor"], row["parent_coin"], row["gaps"]
            via = "origin" if w is None else f"r{p} + {w}"
            spread = "none" if not gaps["count"] else f"{gaps['first']}..{gaps['last']}"
            print(f"{row['residue']:7} {row['minimum']:9}   {via:22} {spread}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    build_cmd = commands.add_parser("build", help="compute residue minima from denominations")
    build_cmd.add_argument("coins", type=int, nargs="+")
    build_cmd.add_argument("--save", type=Path, help="write reusable JSON certificate")
    build_cmd.add_argument("--table", action="store_true", help="print each normalized gap progression")
    build_cmd.add_argument("--json", action="store_true", help="print a machine-readable summary")
    verify_cmd = commands.add_parser("verify", help="verify source, paths and all edge inequalities")
    verify_cmd.add_argument("certificate")
    ask = commands.add_parser("query", help="verify the certificate once, then explain each target")
    ask.add_argument("certificate")
    ask.add_argument("targets", nargs="+", type=int)
    ask.add_argument("--json", action="store_true")
    window = commands.add_parser("gaps", help="count gaps in an inclusive interval without enumeration")
    window.add_argument("certificate")
    window.add_argument("start", type=int)
    window.add_argument("end", type=int)
    select = commands.add_parser("kth-gap", help="locate a one-based gap and show its consecutive ranks")
    select.add_argument("certificate")
    select.add_argument("index", type=int)
    for command in (window, select):
        command.add_argument("--domain", choices=("ambient", "normalized"), default="ambient",
                             help="original nonnegative integers (default) or gcd-normalized units")
        command.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.action == "build":
            cert = checked(build(args.coins))
            if args.save:
                save(cert, args.save)
            if args.json:
                report = summary(cert)
                if args.table:
                    report["normalized_residues"] = list(residue_rows(cert))
                print(json.dumps(report))
            else:
                human_summary(cert, args.table)
        elif args.action == "verify":
            cert = load(args.certificate)
            print(f"VERIFIED {cert['modulus']} residue minima for denominations {cert['coins']}")
        elif args.action in ("gaps", "kth-gap"):
            index = GapIndex(load(args.certificate), args.domain)
            if args.action == "gaps":
                result = index.interval(args.start, args.end)
                message = (f"{args.domain} [{args.start}, {args.end}] has {result['count']} gaps "
                           f"({result['on_lattice']} on lattice, {result['off_lattice']} off lattice).")
            else:
                result = index.select(args.index)
                message = (f"{args.domain} gap #{args.index} = {result['value']} "
                           f"({result['reason']}). Cumulative count rises "
                           f"from {result['rank_before']} to {result['rank_through']}.")
            print(json.dumps(result) if args.json else message)
        else:
            cert = load(args.certificate)
            answers = [query(cert, n) for n in args.targets]
            if args.json:
                print(json.dumps(answers))
            else:
                for a in answers:
                    print(human_answer(a))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"mint: {exc}\n")


if __name__ == "__main__":
    main()
