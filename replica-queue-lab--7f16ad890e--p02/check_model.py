"""Hand-check a trace with two cancellations, a tie, a queue, and reordered departures."""

import csv
import sys
from model import Job, estimate, replay, theory


def main():
    stream = [Job(0, 4, 1), Job(0.5, 1, 2), Job(1, 2, 2), Job(1.6, 3, 0.5)]
    trace = list(replay(stream))
    assert [r["base_end"] for r in trace] == [4, 1.5, 3.5, 6.5]
    assert [r["race_end"] for r in trace] == [1, 2, 4, 4.5]
    assert sum(r["race_work"] for r in trace) == 9
    assert sum(r["unused_replica_work"] for r in trace) == 4.5
    run = estimate(trace, 0, 0.8, 1)
    assert run["base_outstanding_end"] == run["race_outstanding_end"] == 3
    assert run["race_mean"] is None and run["base_mean"] is not None
    assert theory(0.5, 1)["race_mean_theory"] is None
    writer = csv.DictWriter(sys.stdout, fieldnames=trace[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(trace)


if __name__ == "__main__":
    main()
