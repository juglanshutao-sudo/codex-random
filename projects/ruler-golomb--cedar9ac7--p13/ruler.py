"""Integer Golomb rulers. Exact endpoint search and coordinate audit."""
import argparse
import json
from itertools import combinations


def audit(coords, show_pairs=False):
    if not 1 <= len(coords) <= 256:
        raise ValueError("check expects 1 to 256 coordinates")
    marks = sorted(coords)
    for a, b in zip(marks, marks[1:]):
        if a == b:
            return {"valid": False, "reason": "duplicate-mark", "coordinate": a,
                    "input_indices": [i for i, x in enumerate(coords) if x == a][:2]}
    pairs = {}
    for a, b in combinations(marks, 2):
        d = b - a
        if d in pairs:
            return {"valid": False, "reason": "distance-collision", "distance": d,
                    "pairs": [pairs[d], [a, b]]}
        pairs[d] = [a, b]
    result = {"valid": True, "order": len(marks), "length": marks[-1] - marks[0],
              "distinct_distances": len(pairs)}
    if show_pairs:
        result["measurements"] = [{"distance": d, "pair": pairs[d]} for d in sorted(pairs)]
    return result


def fixed_length(order, length):
    """DFS for exactly this endpoint. Bits represent distances incident to any chosen pair."""
    nodes = 0

    def search(prefix, used):
        nonlocal nodes
        nodes += 1
        remaining = order - 1 - len(prefix)
        if remaining == 0:
            if order > 2 and prefix[1] >= length - prefix[-1]:
                return None
            return [*prefix, length]
        for x in range(prefix[-1] + 1, length - remaining + 1):
            new = 1 << (length - x)
            for mark in prefix:
                bit = 1 << (x - mark)
                if bit & new:
                    break
                new |= bit
            else:
                if not used & new:
                    answer = search([*prefix, x], used | new)
                    if answer is not None:
                        return answer
        return None

    if order == 1:
        return ([0] if length == 0 else None), 1
    return search([0], 1 << length), nodes


def solve(order):
    if not 1 <= order <= 9:
        raise ValueError("solve expects an order from 1 through 9")
    trials = []
    # Consecutive power-of-two gaps supply a constructive, finite upper bound.
    for length in range(order * (order - 1) // 2, 1 << (order - 1)):
        marks, nodes = fixed_length(order, length)
        trials.append((length, nodes))
        if marks is not None:
            return {"format": "golomb-optimum/1", "order": order,
                    "length": length, "marks": marks}, trials
    raise RuntimeError("constructive upper bound exhausted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("solve", help="emit a JSON optimum for 1–9 marks")
    search.add_argument("order", type=int)
    check = commands.add_parser("check", help="audit raw integer coordinates")
    check.add_argument("marks", type=int, nargs="+")
    check.add_argument("--pairs", action="store_true", help="include the full distance table for a valid ruler")
    args = parser.parse_args()
    try:
        if args.command == "solve":
            result, _ = solve(args.order)
        else:
            result = audit(args.marks, args.pairs)
    except ValueError as err:
        parser.error(str(err))
    print(json.dumps(result, ensure_ascii=False))
    return int(result.get("valid") is False)


if __name__ == "__main__":
    raise SystemExit(main())
