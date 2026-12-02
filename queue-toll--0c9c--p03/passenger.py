"""Inspect one ticket across the four whole-system counterfactuals."""
import argparse
from pathlib import Path
from lab import load
from model import POLICIES, simulate


def explain(tickets, number, walk):
    if not 0 <= number < len(tickets):
        raise ValueError(f"ticket must be in 0..{len(tickets)-1}")
    original = tickets[number]
    print(f"ticket {number} | arrival {original.arrival} min | service {original.service} min")
    for policy in POLICIES:
        visits, trace = simulate(tickets, policy, walk, log=True)
        v = visits[number]
        wait = v.start - original.arrival
        if policy == 'static':
            baseline = wait
        ahead = [i for i, (t, other) in enumerate(zip(tickets, visits))
                 if t.arrival > original.arrival and other.start < v.start]
        print(f"\n{policy:8} wait {wait:4} min   Δ {wait-baseline:+4}   "
              f"later arrivals served first {len(ahead)}")
        path = []
        for now, kind, person, server in trace:
            if person == number:
                place = 'pool' if kind == 'join' and policy == 'pool' else f'S{server}'
                path.append(f"{now} {kind} {place}")
        print('  ' + ' → '.join(path))
        if ahead:
            print('  overtaking ticket IDs: ' + ','.join(map(str, ahead)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--ticket', type=int, required=True, help='zero-based row number')
    parser.add_argument('--walk', type=int, default=2)
    args = parser.parse_args()
    try:
        explain(load(args.input), args.ticket, args.walk)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Input error: {exc}\n")
