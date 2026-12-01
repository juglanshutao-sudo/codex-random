"""Print every efficient quality/stability compromise for one edited paragraph."""
import argparse
from pathlib import Path

from breakwater import check, optimize, read_words


def frontier(lengths, width, original):
    """Return (squared slack, symmetric-difference count, cuts), ordered by churn."""
    check(lengths, width)
    n = len(lengths)
    old = set(original)
    # Per prefix store (signed churn -> (quality, predecessor, predecessor churn)).
    states = [{0: (0, 0, 0)}]
    for end in range(1, n+1):
        offers = {}
        used = -1
        adjustment = 0 if end == n else (-1 if end in old else 1)
        for start in range(end-1, -1, -1):
            used += lengths[start] + 1
            if used > width:
                break
            line_cost = 0 if end == n else (width-used)**2
            for old_delta, (prefix_cost, _, _) in states[start].items():
                delta = old_delta + adjustment
                offer = (prefix_cost + line_cost, start, old_delta)
                if delta not in offers or offer < offers[delta]:
                    offers[delta] = offer
        # Future cost from the same endpoint is independent of preceding breaks.
        keep = {}
        best_quality = float("inf")
        for delta in sorted(offers):
            if offers[delta][0] < best_quality:
                keep[delta] = offers[delta]
                best_quality = offers[delta][0]
        states.append(keep)
    for delta, (quality, _, _) in states[-1].items():
        cuts = []
        end, key = n, delta
        while end:
            _, end, key = states[end][key]
            if end:
                cuts.append(end)
        yield quality, delta + len(old), tuple(reversed(cuts))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("--width", type=int, default=40)
    args = p.parse_args()
    try:
        old, new = read_words(args.before), read_words(args.after)
        if len(old) != len(new) or sum(x != y for x, y in zip(old, new)) != 1:
            raise ValueError("expected exactly one word replacement")
        base = optimize(list(map(len,old)), args.width)
        for quality, churn, cuts in frontier(list(map(len,new)), args.width, base):
            print(f"raggedness={quality} break_changes={churn} internal_breaks={list(cuts)}")
    except (ValueError, OSError) as e:
        p.exit(2, f"frontier: {e}\n")


if __name__ == "__main__":
    main()
