"""Exact shared-stream pattern races. Python standard library only."""
import argparse
import json
from collections import defaultdict
from fractions import Fraction as F
from functools import cache
from math import sqrt
from random import Random


def validate(a, b, p):
    if not 2 <= len(a) <= 5 or len(a) != len(b) or a == b:
        raise ValueError("patterns must be distinct, equal in length and 2–5 symbols long")
    if set(a + b) - set("HT"):
        raise ValueError("use only H and T")
    if not 0 < p < 1:
        raise ValueError("heads probability must be strictly between 0 and 1")


def prefixes(targets):
    return sorted({word[:i] for word in targets for i in range(len(word))},
                  key=lambda s: (len(s), s))


def transition(state, symbol, targets, states):
    extended = state + symbol
    if extended in targets:
        return extended
    return max((prefix for prefix in states if extended.endswith(prefix)), key=len)


def solve(rows):
    """Gauss-Jordan on an augmented rational matrix with two right sides."""
    n = len(rows)
    for j in range(n):
        k = next(i for i in range(j, n) if rows[i][j])
        rows[j], rows[k] = rows[k], rows[j]
        pivot = rows[j][j]
        rows[j] = [x / pivot for x in rows[j]]
        for i in range(n):
            if i != j and rows[i][j]:
                factor = rows[i][j]
                rows[i] = [x - factor * y for x, y in zip(rows[i], rows[j])]
    return [(r[-2], r[-1]) for r in rows]


def chain(targets, p):
    """First target win probability and remaining mean tosses from every prefix."""
    states = prefixes(targets)
    rows, edges = [], []
    for i, state in enumerate(states):
        row = [F(0)] * (len(states) + 2)
        row[i] = row[-1] = F(1)
        destinations = {}
        for symbol, mass in (("H", p), ("T", 1 - p)):
            dest = transition(state, symbol, targets, states)
            destinations[symbol] = dest
            if dest == targets[0]:
                row[-2] += mass
            elif dest not in targets:
                row[states.index(dest)] -= mass
        rows.append(row)
        edges.append(destinations)
    return {state: {**edge, "win_a": win, "mean_remaining": mean}
            for state, edge, (win, mean) in zip(states, edges, solve(rows))}


@cache
def single(target, p):
    return chain((target,), p)[""]["mean_remaining"]


def overlap(a, b):
    return sum(2**i for i in range(1, len(a) + 1) if a.endswith(b[:i]))


def conway(a, b):
    lead_a = overlap(b, b) - overlap(b, a)
    lead_b = overlap(a, a) - overlap(a, b)
    return F(lead_a, lead_a + lead_b)


def direction(n):
    return (n > 0) - (n < 0)


def compare(wa, wb, win):
    prediction = direction(wb - wa)
    outcome = direction(win - F(1, 2))
    if not prediction and not outcome:
        return "both_tied"
    if not prediction:
        return "waiting_tied"
    if not outcome:
        return "race_tied"
    return "correct" if prediction == outcome else "reversed"


def analyze(a, b, p):
    validate(a, b, p)
    states = chain((a, b), p)
    win = states[""]["win_a"]
    wa, wb = single(a, p), single(b, p)
    return {"A": a, "B": b, "p_H": p, "win_A": win,
            "wait_A_alone": wa, "wait_B_alone": wb,
            "mean_race_tosses": states[""]["mean_remaining"],
            "baseline": compare(wa, wb, win), "states": states}


def trials(a, b, p, runs, seed, cap):
    validate(a, b, p)
    if runs <= 0 or cap <= 0:
        raise ValueError("runs and cap must be positive")
    rng = Random(seed)
    for _ in range(runs):
        window = ""
        for step in range(1, cap + 1):
            flip = "H" if rng.randrange(p.denominator) < p.numerator else "T"
            window = (window + flip)[-len(a):]
            if window == a or window == b:
                yield window, step
                break
        else:
            yield "open", cap


def wilson(successes, n):
    z = 1.959963984540054
    rate = successes / n
    d = 1 + z*z/n
    center = (rate + z*z/(2*n)) / d
    radius = z * sqrt(rate*(1-rate)/n + z*z/(4*n*n)) / d
    lower = 0.0 if successes == 0 else max(0., center-radius)
    upper = 1.0 if successes == n else min(1., center+radius)
    return lower, upper


def summarize(a, b, outcomes):
    n = len(outcomes)
    wins = sum(w == a for w, _ in outcomes)
    losses = sum(w == b for w, _ in outcomes)
    undecided = n-wins-losses
    return {"runs": n, "A_wins": wins, "B_wins": losses, "open": undecided,
            "open_fraction": undecided/n, "empirical_win_bounds": [wins/n, (wins+undecided)/n],
            "wilson95_envelope": [wilson(wins, n)[0], wilson(wins+undecided, n)[1]],
            "mean_capped_tosses": sum(t for _, t in outcomes)/n}


def finite_horizon(a, b, p, states, horizon):
    """Propagate exact first-hit mass and record what the observation window misses."""
    if not 0 <= horizon <= 250:
        raise ValueError("horizon must be in 0..250")
    active = {"": F(1)}
    won = {a: F(0), b: F(0)}
    truncated_mean = F(0)
    for _ in range(horizon):
        truncated_mean += sum(active.values())
        upcoming = defaultdict(F)
        for prefix, mass in active.items():
            for symbol, chance in (("H", p), ("T", 1 - p)):
                destination = states[prefix][symbol]
                if destination in won:
                    won[destination] += mass * chance
                else:
                    upcoming[destination] += mass * chance
        active = upcoming
    survival = sum(active.values(), F(0))
    remaining_a = sum((mass * states[key]["win_a"] for key, mass in active.items()), F(0))
    assert won[a] + won[b] + survival == 1 and won[a] + remaining_a == states[""]["win_a"]
    return {"toss_limit": horizon, "A_by_limit": won[a], "B_by_limit": won[b],
            "still_open": survival, "mean_capped_tosses": truncated_mean,
            "A_wins_after_limit": remaining_a, "open_prefix_masses": dict(active)}


def parse_p(s):
    try:
        return F(s)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("use a rational probability, e.g. 1/3") from exc


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("a", help="first H/T pattern")
    cli.add_argument("b", help="second H/T pattern")
    cli.add_argument("--heads", type=parse_p, default=F(1, 2))
    cli.add_argument("--simulate", type=int, metavar="RUNS")
    cli.add_argument("--seed", type=int, default=880302)
    cli.add_argument("--cap", type=int, default=1000, help="toss limit per simulated trial")
    cli.add_argument("--horizon", type=int, help="exact finite-window first-hit probabilities, 0..250")
    cli.add_argument("--trace", metavar="FLIPS", help="follow a specified shared stream until first hit")
    args = cli.parse_args()
    try:
        result = analyze(args.a, args.b, args.heads)
        if args.horizon is not None:
            result["finite_window"] = finite_horizon(args.a, args.b, args.heads, result["states"], args.horizon)
        if args.cap < 1:
            raise ValueError("cap must be positive")
        if args.simulate is not None:
            outcomes = list(trials(args.a, args.b, args.heads, args.simulate, args.seed, args.cap))
            result["simulation"] = {"seed": args.seed, "cap": args.cap,
                                    **summarize(args.a, args.b, outcomes)}
        if args.trace is not None:
            if set(args.trace) - set("HT"):
                raise ValueError("trace accepts only H and T")
            state, path = "", []
            for symbol in args.trace:
                state = result["states"][state][symbol]
                path.append([symbol, state])
                if state in (args.a, args.b):
                    break
            result["trace"] = {"steps": path, "outcome": state if state in (args.a, args.b) else "open"}
    except ValueError as exc:
        cli.error(str(exc))
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
