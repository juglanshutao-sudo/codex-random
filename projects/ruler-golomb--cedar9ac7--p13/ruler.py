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


def fixed_length(order, length, collect_all=False):
    """Return representative rulers and the number of valid prefixes inspected."""
    answers = []
    nodes = 0

    def search(prefix, used):
        nonlocal nodes
        nodes += 1
        remaining = order - 1 - len(prefix)
        if remaining == 0:
            if order == 2 or prefix[1] < length - prefix[-1]:
                answers.append([*prefix, length])
            return

        # Between x and the endpoint lie 'remaining' distinct adjacent gaps.
        # None can be a distance already formed by the prefix and endpoint.
        available = ~used & ~1
        tail_min = 0
        for _ in range(remaining):
            smallest_bit = available & -available
            tail_min += smallest_bit.bit_length() - 1
            available ^= smallest_bit
        upper = length - tail_min
        if len(prefix) > 1:
            # Final gap exceeds first; reserve one site for each other interior.
            upper = min(upper, length - prefix[1] - remaining)
        for x in range(prefix[-1] + 1, upper + 1):
            endpoint_bit = 1 << (length - x)
            if endpoint_bit & used:
                continue
            new = endpoint_bit
            for mark in prefix:
                bit = 1 << (x - mark)
                if bit & (new | used):
                    break
                new |= bit
            else:
                search([*prefix, x], used | new)
                if answers and not collect_all:
                    return

    if order == 1:
        return ([[0]] if length == 0 else []), 1
    search([0], 1 << length)
    return answers, nodes


def solve(order, collect_all=False):
    if not 1 <= order <= 10:
        raise ValueError("solve expects an order from 1 through 10")
    trials = []
    # Consecutive power-of-two gaps supply a constructive, finite upper bound.
    for length in range(order * (order - 1) // 2, 1 << (order - 1)):
        rulers, nodes = fixed_length(order, length, collect_all)
        trials.append((length, nodes))
        if rulers:
            if collect_all:
                return {"format": "golomb-family/1", "order": order,
                        "length": length, "representatives": rulers}, trials
            return {"format": "golomb-optimum/1", "order": order,
                    "length": length, "marks": rulers[0]}, trials
    raise RuntimeError("constructive upper bound exhausted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("solve", help="emit a JSON optimum for 1–10 marks")
    search.add_argument("order", type=int)
    search.add_argument("--all", action="store_true", help="emit every optimum up to reflection")
    check = commands.add_parser("check", help="audit raw integer coordinates")
    check.add_argument("marks", type=int, nargs="+")
    check.add_argument("--pairs", action="store_true", help="include the full distance table for a valid ruler")
    args = parser.parse_args()
    try:
        if args.command == "solve":
            result, _ = solve(args.order, args.all)
        else:
            result = audit(args.marks, args.pairs)
    except ValueError as err:
        parser.error(str(err))
    print(json.dumps(result, ensure_ascii=False))
    return int(result.get("valid") is False)


if __name__ == "__main__":
    raise SystemExit(main())
