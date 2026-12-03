"""Build a bounded Pocklington certificate or a receipt explaining the search."""
import argparse
import json
from itertools import chain
from math import gcd, isqrt

FORMAT = "prime-affidavit/1"


def trial_parts(value, limit):
    """Trial-divide a positive value, yielding potential prime divisors."""
    rest, d = value, 2
    while d <= limit and rest > 1:
        if d*d > rest:
            yield rest
            return
        if rest % d == 0:
            yield d
            while rest % d == 0:
                rest //= d
        d = 3 if d == 2 else d + 2


def build(n, trial=1000, bases=64, nodes=512, hints=(), factor_hints=()):
    def bounded(value, low, high, label):
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"{label} must be an integer in [{low}, {high}]")
    bounded(n, 2, 2**128-1, "target")
    bounded(trial, 0, 100000, "trial")
    bounded(bases, 0, 256, "bases")
    bounded(nodes, 1, 512, "nodes")
    if not isinstance(factor_hints, (list, tuple)):
        raise ValueError("recursive hints must be a JSON array of [parent, factor] pairs")
    if len(hints) + len(factor_hints) > 128:
        raise ValueError("at most 128 root and recursive hints combined")
    candidates_by_parent = {}
    for row in chain(((n, q) for q in hints), factor_hints):
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            raise ValueError("each recursive hint must be a [parent, factor] pair")
        parent, q = row
        bounded(parent, 3, n, "hint parent")
        bounded(q, 2, parent-1, f"hint for {parent}")
        if (parent-1) % q:
            raise ValueError(f"hint {q} does not divide {parent}-1")
        candidates_by_parent.setdefault(parent, []).append(q)

    visits = 0

    def prove(value):
        nonlocal visits
        visits += 1
        header = {"format": FORMAT, "n": value}
        if value == 2:
            return dict(header, status="prime", proof={"n": 2})

        def composite(**witness):
            return dict(header, status="composite", witness=witness)

        # The first divisor of value is a reusable composite witness.
        for d in trial_parts(value, trial):
            if d < value:
                return composite(factor=d)
            break

        F, R = 1, value - 1
        edges = []
        attempts = []

        def receipt(reason, retry, **detail):
            progress = {"attempted_factors": attempts} if attempts else {}
            return dict(header, status="inconclusive", reason=reason, F=F, R=R,
                        factors=[{"q": edge["q"], "e": edge["e"]} for edge in edges],
                        minimum_F=isqrt(value)+1, additional_F_needed=max(0, isqrt(value)+1-F),
                        retry=retry, **progress, **detail)

        inspected = set()
        for q in chain(candidates_by_parent.get(value, ()), trial_parts(value-1, trial)):
            if q in inspected or R % q:
                continue
            inspected.add(q)
            if visits >= nodes:
                attempts.append({"q": q, "status": "unstarted", "reason": "node-limit"})
                return receipt("node-limit", ["Raise --nodes up to 512 or prioritize a sufficient factor with --hint."])
            child = prove(q)
            if child["status"] != "prime":
                # Retain the exact failing branch. A composite q says nothing about value.
                attempts.append({"q": q, **{key: val for key, val in child.items()
                                            if key not in ("n", "format")}})
                continue
            e = 0
            while R % q == 0:
                F *= q
                R //= q
                e += 1
            edges.append({"q": q, "e": e, "proof": child["proof"]})
            if F*F > value:
                break
        if F*F <= value:
            pending = [attempt for attempt in attempts if attempt["status"] == "inconclusive"]
            if pending:
                actions = dict.fromkeys(action for child in pending for action in child["retry"])
                return receipt("child-inconclusive", list(actions))
            return receipt("insufficient-factorization",
                           [f"Raise --trial up to 100000 or add a divisor of {value}-1 to --hints."])
        for edge in edges:
            for a in range(2, min(value, 2+bases)):
                d = gcd(a, value)
                if 1 < d < value:
                    return composite(factor=d)
                if pow(a, value-1, value) != 1:
                    return composite(fermat_base=a)
                d = gcd(pow(a, (value-1)//edge["q"], value)-1, value)
                if d == 1:
                    edge["a"] = a
                    break
                if d < value:
                    return composite(factor=d)
            else:
                return receipt("witness-limit",
                               ["Raise --bases up to 256 or choose a different sufficient factorization."],
                               q_without_witness=edge["q"], bases_tried=min(bases, value-2))
        return dict(header, status="prime", proof={"n": value, "F": F, "R": R, "factors": edges})

    result = prove(n)
    if result["status"] == "inconclusive":
        result["budget"] = {"trial_limit": trial, "bases_per_q": bases, "nodes": nodes,
                            "visited": visits}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int)
    parser.add_argument("--trial", type=int, default=1000, help="largest trial divisor per scan")
    parser.add_argument("--bases", type=int, default=64, help="base attempts per prime factor")
    parser.add_argument("--nodes", type=int, default=512, help="total recursive calls")
    parser.add_argument("--hint", action="append", type=int, default=[], help="divisor of root n-1")
    parser.add_argument("--hints", metavar="FILE", help="JSON [parent, factor] pairs for any visited node")
    args = parser.parse_args()
    try:
        rows = []
        if args.hints:
            with open(args.hints, "rb") as source:
                raw = source.read(32769)
            if len(raw) > 32768:
                raise ValueError("hint file exceeds 32 KiB")
            rows = json.loads(raw.decode("utf-8"))
        result = build(args.n, args.trial, args.bases, args.nodes, args.hint, rows)
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 3 if result["status"] == "inconclusive" else 0


if __name__ == "__main__":
    raise SystemExit(main())
