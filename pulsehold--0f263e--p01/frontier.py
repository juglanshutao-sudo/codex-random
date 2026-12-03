"""Describe passenger tradeoffs across forecast drift on a frozen holdout."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from ablation import MatchedControls, paired, read_study
from pulsehold import bounded, ledger, write_csv

GROUPS = ("transfer", "ride", "downstream")



@dataclass
class DayCosts:
    transfer: float = 0.
    ride: float = 0.
    downstream: float = 0.
    total: float = 0.
    hold_s: int = 0
    missed: int = 0
    pulses: int = 0

    def add(self, entry):
        self.transfer += entry.transfer
        self.ride += entry.ride
        self.downstream += entry.downstream
        self.total += entry.total
        self.hold_s += entry.hold
        self.missed += entry.missed
        self.pulses += 1


def jitter_seconds(day, index, seed, radius):
    # Fixed for a signal throughout the scan, and independent of its features.
    digest = hashlib.sha256(f"{seed}/{day}/{index}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % (2 * radius + 1) - radius


def run_grid(pulses, models, shifts, radius, seed):
    days, people, frontier, jitters, crossings = [], [], [], [], []
    rules = ("distribution", models.comparator)
    h = models.headway
    for panel, amplitude in (("aligned", 0), ("jittered", radius)):
        jitter = [jitter_seconds(p.day, p.index, seed, amplitude) for p in pulses]
        if amplitude:
            jitters.extend(dict(day=p.day, index=p.index, jitter_s=j) for p, j in zip(pulses, jitter))
        previous_missed = {}
        for shift in shifts:
            summed = defaultdict(DayCosts)
            counts = defaultdict(lambda: [0.] * 3)
            comparison_notes = defaultdict(lambda: [0, 0])
            for p, j in zip(pulses, jitter):
                t = bounded(p.arrival + j + shift, h)
                event = replace(p, arrival=t)
                s = p.signal
                counts[p.day][0] += s.transfers
                counts[p.day][1] += s.onboard
                counts[p.day][2] += 2 * h / 60 * s.rate
                for r in rules:
                    cap = models.action(r, event)
                    c = ledger(s, t, cap, h)
                    summed[p.day, r].add(c)
                    key = (p.day, p.index, r)
                    if key in previous_missed:
                        diff = c.missed - previous_missed[key]
                        if diff:
                            comparison_notes[r][0 if diff > 0 else 1] += abs(diff)
                            if shift == 16 and shift - 1 in shifts:
                                crossings.append(dict(panel=panel, day=p.day, index=p.index, rule=r,
                                                      previous_shift=15, shift=16, eta=s.eta, arrival=t,
                                                      cap=cap, transfers=s.transfers,
                                                      missed_increase=diff))
                    previous_missed[key] = c.missed
            contrasts = {}
            for component in (*GROUPS, "total"):
                differences = [(getattr(summed[d, rules[0]], component) - getattr(summed[d, rules[1]], component)) /
                               summed[d, rules[0]].pulses for d in sorted(counts)]
                contrasts[component] = paired(differences)
            for d in sorted(counts):
                for r in rules:
                    days.append(dict(panel=panel, shift_s=shift, day=d, rule=r, **asdict(summed[d, r]),
                                     transfer_people=int(counts[d][0]),
                                     onboard_people=int(counts[d][1]), downstream_people=counts[d][2]))
            for k, component in enumerate(GROUPS):
                exposure = sum(ex[k] for ex in counts.values())
                totals = [sum(getattr(summed[d, r], component) for d in counts) for r in rules]
                m, lo, hi = contrasts[component]
                people.append(dict(panel=panel, shift_s=shift, group=component, people=exposure,
                                   distribution_person_minutes=totals[0], comparator_person_minutes=totals[1],
                                   delta_seconds_per_person=(totals[0]-totals[1])*60/exposure if exposure else "",
                                   delta_minutes_per_pulse=m, day_ci_low=lo, day_ci_high=hi))
            m, lo, hi = contrasts["total"]
            frontier.append(dict(panel=panel, shift_s=shift, baseline=rules[1], delta=m, low=lo, high=hi,
                                 point="saving" if m < 0 else "cost" if m > 0 else "tie",
                                 pointwise="saving" if hi < 0 else "cost" if lo > 0 else "unresolved",
                                 new_misses_distribution=comparison_notes[rules[0]][0],
                                 recovered_distribution=comparison_notes[rules[0]][1],
                                 new_misses_comparator=comparison_notes[rules[1]][0],
                                 recovered_comparator=comparison_notes[rules[1]][1]))
    return frontier, people, days, jitters, crossings


def runs(rows, key):
    """Report consecutive sampled values sharing a classification; no interpolation."""
    answer = []
    for row in rows:
        if answer and row[key] == answer[-1]["classification"]:
            answer[-1]["through_s"] = row["shift_s"]
        else:
            answer.append(dict(from_s=row["shift_s"], through_s=row["shift_s"], classification=row[key]))
    return answer


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--study", type=Path, default=Path("evidence/frozen"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--stop", type=int, default=60)
    ap.add_argument("--jitter", type=int, default=7, help="off-grid diagnostic radius in seconds")
    ap.add_argument("--seed", type=int, default=731, help="off-grid jitter seed")
    args = ap.parse_args()
    if not 0 <= args.stop - args.start <= 600 or not 0 <= args.jitter <= 120:
        ap.error("use an ordered scan at most 600 seconds wide and jitter radius 0..120")
    manifest, splits = read_study(args.study)
    models = MatchedControls(manifest, splits)
    rows, people, days, jitter, crossings = run_grid(
        splits["test"], models, range(args.start, args.stop + 1), args.jitter, args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    for fname, data in (("drift", rows), ("passenger-groups", people), ("paired-days", days)):
        write_csv(args.out / (fname + ".csv"), data)
    # Emit headers even when a custom scan has no 15→16 boundary or off-grid perturbation.
    for fname, data, fields in (
        ("jitter", jitter, ("day", "index", "jitter_s")),
        ("crossings-15-16", crossings, ("panel", "day", "index", "rule", "previous_shift", "shift",
                                       "eta", "arrival", "cap", "transfers", "missed_increase"))):
        with (args.out / (fname + ".csv")).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    intervals = {}
    for panel in ("aligned", "jittered"):
        panel_rows = [r for r in rows if r["panel"] == panel]
        intervals[panel] = {k: runs(panel_rows, k) for k in ("point", "pointwise")}
        print(panel, json.dumps(intervals[panel]))
    result = dict(analysis="exploratory; intervals pointwise across 32 paired holdout days",
                  start_s=args.start, stop_s=args.stop, step_s=1, jitter_radius_s=args.jitter,
                  jitter_seed=args.seed, comparator=models.comparator, intervals=intervals)
    (args.out / "ranges.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
