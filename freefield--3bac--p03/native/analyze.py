"""Report a captured callback trace at 75%, 100% and 125% of peak demand."""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from freefield import POLICIES, load_trace, replay, summarize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    with args.trace.open(newline="") as stream:
        requests = load_trace(stream)
    if not requests:
        parser.error("a nonempty captured trace is required")
    live = peak = 0
    events = [(r.arrival, 1, r.size) for r in requests]
    events.extend((r.departure, 0, -r.size) for r in requests)
    for _, _, delta in sorted(events):
        live += delta
        peak = max(live, peak)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("peak_live", "percent", "arena", "policy", "offered", "fragmentation",
                     "capacity", "rejected", "accepted_units"))
    for percent in (75, 100, 125):
        capacity = max(1, peak * percent // 100)
        for policy in POLICIES:
            result = summarize(replay(requests, capacity, policy))
            writer.writerow((peak, percent, capacity, policy, result["offered"],
                             result["fragmentation"], result["capacity"], result["rejected"],
                             result["accepted_units"]))


if __name__ == "__main__":
    main()
