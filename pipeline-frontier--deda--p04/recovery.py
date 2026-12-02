"""Measure time to a full backlog-free cycle after the half-season phase flip."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean
import sys

from inventory import CHANGE, PERIOD, POLICIES, demand_path, simulate
from study import SEEDS, save_csv


def first_clear_window(backlogs, window=PERIOD):
    """Return 1-based confirmation duration or None if right-censored."""
    if window < 1:
        raise ValueError("window must be positive")
    streak = 0
    for elapsed, backlog in enumerate(backlogs, start=1):
        streak = streak + 1 if backlog == 0 else 0
        if streak == window:
            return elapsed
    return None


def aggregate(records):
    events = sorted(row["observed_periods"] for row in records if row["event"])
    median_rank = (len(records) + 1) // 2
    return {
        "seeds": len(records),
        "confirmed": len(events),
        "censored": len(records) - len(events),
        "median_confirmation": events[median_rank - 1] if len(events) >= median_rank else None,
        "restricted_mean_wait_48": mean(row["observed_periods"] for row in records),
        "event_counts_by_elapsed": dict(sorted(Counter(events).items())),
    }


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    ledgers, cases = [], []
    for seed in SEEDS:
        history, demands = demand_path("flip", seed)
        for name in POLICIES:
            series = list(simulate(history, demands, name, 2, 3, 4))[CHANGE:]
            elapsed = first_clear_window([r.backlog for r in series])
            cases.append(dict(seed=seed, policy=name, event=int(elapsed is not None),
                observed_periods=elapsed if elapsed is not None else len(series),
                confirmation_t=CHANGE + elapsed - 1 if elapsed is not None else ""))
            for row in series:
                ledgers.append(dict(seed=seed, policy=name, t=row.t, demand=row.demand, immediate=row.immediate,
                    old_fill=row.old_fill, backlog=row.backlog, retail_road=row.retail_road, supply_road=row.supply_road))
    summary = {name: aggregate([r for r in cases if r["policy"] == name]) for name in POLICIES}
    save_csv(out / "recovery-traces.csv", ledgers)
    save_csv(out / "recovery-cases.csv", cases)
    content = json.dumps(summary, indent=2) + "\n"
    (out / "recovery.json").write_text(content, encoding="utf-8")
    print(content, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    try:
        run(parser.parse_args().directory)
    except OSError as error:
        sys.exit(f"I/O error: {error}")
