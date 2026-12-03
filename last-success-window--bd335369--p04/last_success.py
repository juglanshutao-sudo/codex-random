"""Exact single-stop policies for stationary binary Markov trials."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
import sys


@dataclass(frozen=True)
class Trial:
    n: int
    p: F
    rho: F

    def __post_init__(self):
        if self.n < 1:
            raise ValueError("N must be a positive integer")
        if not 0 < self.p < 1:
            raise ValueError("p must lie strictly between 0 and 1")
        lower = -min(self.p / (1 - self.p), (1 - self.p) / self.p)
        if not lower <= self.rho <= 1:
            raise ValueError(f"rho must lie in [{lower}, 1] for p={self.p}")

    @property
    def a(self):
        return self.p * (1 - self.rho)

    @property
    def b(self):
        return self.p + (1 - self.p) * self.rho


@dataclass(frozen=True)
class Row:
    time: int
    stop: F
    wait: F

    @property
    def action(self):
        if self.stop == self.wait:
            return "tie"
        return "stop" if self.stop > self.wait else "wait"


def optimal(trial):
    """Value given the observation, conditional on still having the choice."""
    a, b = trial.a, trial.b
    value_zero = value_one = F(0)
    stop = F(1)
    rows = []
    for time in range(trial.n, 0, -1):
        wait_zero = (1 - a) * value_zero + a * value_one
        wait_one = (1 - b) * value_zero + b * value_one
        rows.append(Row(time, stop, wait_one))
        value_zero, value_one = wait_zero, max(stop, wait_one)
        stop *= 1 - b if time == trial.n else 1 - a
    score = (1 - trial.p) * value_zero + trial.p * value_one
    return list(reversed(rows)), score


def odds_start(trial):
    """Latest start whose inclusive odds sum reaches one, defaulting to time 1."""
    odds = trial.p / (1 - trial.p)
    width_to_one = (odds.denominator + odds.numerator - 1) // odds.numerator
    width = min(trial.n, width_to_one)
    return trial.n - width + 1


def suffix_scores(trial):
    """Score each starting time via the count of ones in a stationary suffix."""
    a, b = trial.a, trial.b
    none = 1 - trial.p
    one_end_zero, one_end_one = F(0), trial.p
    scores = {}
    for start in range(trial.n, 0, -1):
        scores[start] = one_end_zero + one_end_one
        none, one_end_zero, one_end_one = (
            none * (1 - a),
            one_end_zero * (1 - a) + one_end_one * (1 - b),
            none * a,
        )
    return scores


def positions(rows, action):
    return [r.time for r in rows if r.action == action]


def path_result(trial, bits, stops):
    if len(bits) != trial.n or set(bits) - {"0", "1"}:
        raise ValueError(f"path must have exactly {trial.n} binary digits")
    mass = trial.p if bits[0] == "1" else 1 - trial.p
    for prev, curr in zip(bits, bits[1:]):
        chance = trial.b if prev == "1" else trial.a
        mass *= chance if curr == "1" else 1 - chance
    ones = [t for t, bit in enumerate(bits, 1) if bit == "1"]
    last = ones[-1] if ones else None
    selection = next((t for t in ones if t in stops), None)
    return mass, last, selection, selection is not None and selection == last


def exact_text(value):
    """Decimal(int) converts exactly without the interpreter's int-to-str limit."""
    numerator = str(Decimal(value.numerator))
    if value.denominator == 1:
        return numerator
    return f"{numerator}/{Decimal(value.denominator)}"


def report(trial, path=None):
    rows, best = optimal(trial)
    suffix = suffix_scores(trial)
    start = odds_start(trial)
    gain = best - suffix[start]
    print(f"N={trial.n} p={exact_text(trial.p)} rho={exact_text(trial.rho)}   "
          f"P(1|0)={exact_text(trial.a)} P(1|1)={exact_text(trial.b)}")
    print(f"optimal={exact_text(best)} ({float(best):.6%})")
    print(f"odds_start={start} odds_score={exact_text(suffix[start])} ({float(suffix[start]):.6%})")
    print(f"gain={exact_text(gain)} ({float(100*gain):.6f} percentage points)")
    top = max(suffix.values())
    starts = sorted(t for t, score in suffix.items() if score == top)
    print(f"best_suffix_starts={starts} best_suffix_score={exact_text(top)}")
    print("time  stop_given_one  wait_given_one  optimal_action  odds_action")
    for row in rows:
        odds_action = "stop" if row.time >= start else "wait"
        print(f"{row.time:>4}  {exact_text(row.stop)}  {exact_text(row.wait)}  {row.action}  {odds_action}")
    if path is not None:
        plans = {
            "optimal": {r.time for r in rows if r.stop >= r.wait},
            "odds": set(range(start, trial.n + 1)),
        }
        for name, mask in plans.items():
            mass, last, selected, win = path_result(trial, path, mask)
            print(f"path={path} mass={exact_text(mass)} reachable={int(mass > 0)} last={last} "
                  f"{name}_choice={selected} win={int(win)}")


USAGE = """Usage: python last_success.py N p rho [binary-path]
Example: python last_success.py 12 3/10 3/10 000000000011
Use integer, decimal or rational probabilities; -1/4 is accepted.
At a tie either action is optimal; path replay chooses to stop.
"""


def main(args):
    if args in (["-h"], ["--help"]):
        print(USAGE, end="")
        return 0
    if len(args) not in {3, 4}:
        print(USAGE, file=sys.stderr, end="")
        return 2
    try:
        trial = Trial(int(args[0]), F(args[1]), F(args[2]))
        if len(args) == 4:
            path_result(trial, args[3], set())
        report(trial, args[3] if len(args) == 4 else None)
    except (ValueError, ZeroDivisionError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
