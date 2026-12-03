"""Reproduce the fixed grid and exact full-path comparisons using Python's stdlib."""
import argparse
import csv
from fractions import Fraction as F
from io import StringIO
from itertools import product
import json
from math import lcm
from pathlib import Path

from last_success import Trial, odds_start, optimal, path_result, positions, suffix_scores


def enumerate_paths(trial, selected):
    """Integer path weights share one denominator. No Bellman updates."""
    n, p = trial.n, trial.p
    unit = lcm(trial.a.denominator, trial.b.denominator)
    high = [int(trial.a * unit), int(trial.b * unit)]
    denom = p.denominator * unit ** (n - 1)
    total = wins = 0
    marginals = [0] * n
    suffix_deltas = [0] * (n + 2)
    mask_weights = []
    for bits in product((0, 1), repeat=n):
        weight = p.numerator if bits[0] else p.denominator - p.numerator
        for prev, curr in zip(bits, bits[1:]):
            weight *= high[prev] if curr else unit - high[prev]
        total += weight
        ones = [i for i, bit in enumerate(bits, 1) if bit]
        for i in ones:
            marginals[i - 1] += weight
        if not ones:
            continue
        last = ones[-1]
        if next((i for i in ones if i in selected), None) == last:
            wins += weight
        # A suffix wins iff its starting time lies strictly after the penultimate
        # success and no later than the last success.
        first_start = ones[-2] + 1 if len(ones) > 1 else 1
        suffix_deltas[first_start] += weight
        suffix_deltas[last + 1] -= weight
        if n <= 6:
            mask_weights.append((sum(1 << (i - 1) for i in ones), 1 << (last - 1), weight))

    assert total == denom, (trial, "joint mass")
    assert all(F(k, denom) == p for k in marginals), (trial, "marginals")
    running = 0
    by_start = {}
    for t in range(1, n + 1):
        running += suffix_deltas[t]
        by_start[t] = F(running, denom)
    if n <= 6:
        # Earliest selected success is the last success iff the intersection
        # with the stopping mask contains exactly that last-success bit.
        optimum = max(
            sum(w for ones, last, w in mask_weights if ones & mask == last)
            for mask in range(1 << n)
        )
        assert optimum == wins, (trial, "all masks", optimum, wins)
    return F(wins, denom), by_start


def times(values):
    return " ".join(map(str, values))


def csv_text(records):
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=records[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return out.getvalue()


def protocol_grid():
    skipped = 0
    trials = []
    for n, p, rho in product((1, 2, 3, 6, 12), map(F, ("1/5", "3/10", "1/2", "7/10", "4/5")),
                             map(F, ("-1", "-1/2", "-1/4", "0", "3/10", "3/5", "9/10", "1"))):
        try:
            trials.append(Trial(n, p, rho))
        except ValueError:
            skipped += 1
    return trials, skipped


def experiment():
    trials, skipped = protocol_grid()
    scan, suffix_detail, action_detail, witnesses = [], [], [], []
    for trial in trials:
        rows, best = optimal(trial)
        mask = {r.time for r in rows if r.stop >= r.wait}
        suffix = suffix_scores(trial)
        path_win, path_suffix = enumerate_paths(trial, mask)
        assert path_win == best and path_suffix == suffix, trial
        start = odds_start(trial)
        top = max(suffix.values())
        assert best >= top >= suffix[start]
        if trial.rho == 0:
            assert best == suffix[start]
        if trial.n == 1:
            assert best == trial.p
        if trial.rho == 1:
            assert best == trial.p
        if trial.p == F(1, 2) and trial.rho == -1 and trial.n >= 2:
            assert best == 1
        rec = {
            "N": trial.n, "p": trial.p, "rho": trial.rho, "p1_given0": trial.a,
            "p1_given1": trial.b, "strict_stop": times(positions(rows, "stop")),
            "ties": times(positions(rows, "tie")), "odds_start": start,
            "optimal": best, "odds_score": suffix[start], "gain": best - suffix[start],
            "best_suffix_starts": times(sorted(t for t in suffix if suffix[t] == top)),
            "best_suffix": top, "gain_vs_best_suffix": best - top,
            "paths_checked": 2**trial.n, "all_masks_checked": 2**trial.n if trial.n <= 6 else 0,
        }
        scan.append(rec)
        if trial.n != 12 or trial.p != F(3, 10) or trial.rho not in {F(3, 10), F(3, 5)}:
            continue
        if trial.rho == F(3, 5):
            assert best - suffix[start] >= F(1, 10)
        if trial.rho == F(3, 10):
            assert positions(rows, "stop") == [10, 12] and not positions(rows, "tie")
            assert best > top
        for t in sorted(suffix):
            suffix_detail.append({"rho": trial.rho, "start": t, "suffix_score": suffix[t],
                                  "path_sum": path_suffix[t], "optimal_minus_suffix": best - suffix[t]})
        for r in rows:
            action_detail.append({"rho": trial.rho, "time": r.time, "stop_given_one": r.stop,
                                  "wait_given_one": r.wait, "optimal_action": r.action,
                                  "odds_action": "stop" if r.time >= start else "wait"})
        for bits in ["000000000011", "000000000010", "000000000000"]:
            policy_data = {}
            for name, eligible in (("optimal", mask), ("odds", set(range(start, trial.n + 1)))):
                mass, last, choice, win = path_result(trial, bits, eligible)
                policy_data[name] = {"choice": choice, "won": win}
            witnesses.append({"N": trial.n, "p": str(trial.p), "rho": str(trial.rho), "bits": bits,
                              "path_probability": str(mass), "last_success": last, **policy_data})
    npaths = sum(r["paths_checked"] for r in scan)
    summary = (f"grid={len(scan)} valid, {skipped} inadmissible\n"
               f"paths={npaths} joint probability mass and marginal checks passed\n"
               f"exhaustive_stop_masks_cases={sum(bool(r['all_masks_checked']) for r in scan)}\n"
               f"strictly_better_than_every_suffix={sum(r['gain_vs_best_suffix'] > 0 for r in scan)}\n"
               f"gain_at_least_10_percentage_points={sum(r['gain'] >= F(1, 10) for r in scan)}\n")
    return {"scan.csv": csv_text(scan), "suffixes.csv": csv_text(suffix_detail),
            "actions.csv": csv_text(action_detail), "paths.json": json.dumps(witnesses, indent=2)+"\n",
            "checks.txt": summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare bytes with existing output")
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "evidence")
    args = parser.parse_args()
    outputs = experiment()
    print(outputs["checks.txt"], end="")
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        path = args.out / name
        data = content.encode("utf-8")
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                raise SystemExit(f"Mismatch or missing file: {path}")
        else:
            path.write_bytes(data)
    print("Verified" if args.check else "Wrote", len(outputs), "evidence files")


if __name__ == "__main__":
    main()
