"""Compare queue assignments on exactly the same arrivals and hidden service times."""
import argparse
import csv
from math import ceil
from pathlib import Path
from random import Random
from statistics import mean
from model import POLICIES, SCENARIOS, Ticket, generate, simulate


def save(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def load(path):
    with path.open(newline="", encoding="utf-8") as file:
        rows = csv.DictReader(file)
        if rows.fieldnames != ["arrival", "service"]:
            raise ValueError("expected CSV header arrival,service")
        tickets = []
        for line, row in enumerate(rows, 2):
            try:
                if None in row:
                    raise ValueError()
                tickets.append(Ticket(int(row["arrival"]), int(row["service"])))
            except (TypeError, ValueError):
                raise ValueError(f"row {line}: expected two integers") from None
        return tickets


def times(tickets, visits):
    return [v.start - t.arrival for t, v in zip(tickets, visits)]


def quantile(values, p):
    return sorted(values)[ceil(p * len(values)) - 1]


def metrics(tickets, base_wait, visits):
    waits = times(tickets, visits)
    deltas = [w - b for w, b in zip(waits, base_wait)]
    moves = [v.moves for v in visits]
    return dict(wait=mean(waits), p95=quantile(waits, .95), max_wait=max(waits),
                delta=mean(deltas), harmed=mean([d > 0 for d in deltas]),
                helped=mean([d < 0 for d in deltas]), moves=sum(moves), max_moves=max(moves))


def interval(values):
    rng = Random(309713)
    if min(values) == max(values):
        return min(values), max(values)
    draws = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(2000))
    return draws[49], draws[1949]


def sweep(out):
    runs = []
    for scene in SCENARIOS:
        for seed in range(101, 149):
            tickets = generate(scene, seed, 240)
            base, _ = simulate(tickets, "static", 0)
            pool, _ = simulate(tickets, "pool", 0)
            waits = times(tickets, base)
            for walk in (0, 2, 6):
                for policy in POLICIES:
                    if policy == "static":
                        visits = base
                    elif policy == "pool":
                        visits = pool
                    else:
                        visits, _ = simulate(tickets, policy, walk)
                    runs.append(dict(scene=scene, seed=seed, walk=walk, policy=policy,
                                     **metrics(tickets, waits, visits)))
    groups = []
    for scene in SCENARIOS:
        for walk in (0, 2, 6):
            for policy in POLICIES:
                rs = [r for r in runs if (r['scene'], r['walk'], r['policy']) == (scene, walk, policy)]
                lo, hi = interval([r['delta'] for r in rs])
                groups.append(dict(scene=scene, walk=walk, policy=policy, seeds=len(rs),
                                   **{k:mean([r[k] for r in rs]) for k in
                                      ('wait','p95','delta','harmed','helped','moves')},
                                   max_wait=max(r['max_wait'] for r in rs),
                                   max_moves=max(r['max_moves'] for r in rs),
                                   ci_lo=lo, ci_hi=hi))
    save(out / 'replicates.csv', runs)
    save(out / 'summary.csv', groups)
    for g in groups:
        if g['policy'] == 'guarded':
            print(f"{g['scene']:5} walk={g['walk']} Δwait={g['delta']:+.3f} "
                  f"[{g['ci_lo']:+.3f},{g['ci_hi']:+.3f}] hurt={g['harmed']:.1%}")


def replay(tickets, walk, out):
    save(out / 'tickets.csv', [vars(t) for t in tickets])
    base, _ = simulate(tickets, "static", walk)
    waits = times(tickets, base)
    records, events, scores = [], [], []
    for policy in POLICIES:
        visits, trace = simulate(tickets, policy, walk, log=True)
        scores.append(dict(policy=policy, **metrics(tickets, waits, visits)))
        for i, (t, v) in enumerate(zip(tickets, visits)):
            wait = v.start - t.arrival
            records.append(dict(policy=policy, ticket=i, arrival=t.arrival, service=t.service,
                                **vars(v), wait=wait, delta_vs_static=wait-waits[i]))
        for now, action, number, server in trace:
            events.append(dict(policy=policy, time=now, event=action, ticket=number, server=server))
    save(out / 'people.csv', records)
    save(out / 'events.csv', events)
    save(out / 'scores.csv', scores)
    for r in scores:
        print(f"{r['policy']:8} mean={r['wait']:.2f} p95={r['p95']} "
              f"moves={r['moves']} hurt={r['harmed']:.1%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    batch = modes.add_parser('sweep', help='reproduce the predeclared experiment')
    case = modes.add_parser('case', help='compare all policies on one ticket list')
    for mode in (batch, case):
        mode.add_argument('--out', required=True, type=Path)
    source = case.add_mutually_exclusive_group()
    source.add_argument('--input', type=Path, help='CSV with arrival,service columns')
    source.add_argument('--scene', choices=SCENARIOS, default='mixed')
    case.add_argument('--seed', type=int, default=101)
    case.add_argument('--people', type=int, default=240)
    case.add_argument('--walk', type=int, default=2)
    args = parser.parse_args()
    try:
        if args.mode == 'case':
            tickets = load(args.input) if args.input else generate(args.scene, args.seed, args.people)
            simulate(tickets, 'static', args.walk)  # Validate external input before creating files.
            if args.input:
                for name in ('tickets.csv', 'people.csv', 'events.csv', 'scores.csv'):
                    target = args.out / name
                    if target.exists() and target.samefile(args.input):
                        raise ValueError(f"input is also output {target}; choose a different --out")
        args.out.mkdir(parents=True, exist_ok=True)
        if args.mode == 'case':
            replay(tickets, args.walk, args.out)
        else:
            sweep(args.out)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Input/output error: {exc}\n")


if __name__ == '__main__':
    main()
