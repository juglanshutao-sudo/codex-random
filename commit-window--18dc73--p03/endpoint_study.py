"""Measure how finite trace endings change the two registered decision counts."""
import argparse
import csv
import sys

from commit_window import replay, summary
from experiment import COSTS, PER_RECORD, POLICIES, paired_tests, workloads


def sensitivity(counts):
    for count in counts:
        metrics = []
        for name, trace, close in workloads(count):
            for cost in COSTS:
                for policy in POLICIES:
                    batches, confirmations = replay(trace, policy, cost, PER_RECORD, close)
                    metrics.append({"trace": name, "setup_us": cost, "policy": policy.label,
                                    **summary(batches, confirmations)})
        findings = paired_tests(metrics)
        yield {"requests_per_trace": count, "joint_improvements": len(findings["h1_joint_improvements"]),
               "ranking_reversals": len(findings["h2_p99_order_reversals"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts", type=int, nargs="*", default=list(range(249, 265)))
    args = parser.parse_args()
    if any(n <= 0 for n in args.counts):
        parser.error("counts must be positive")
    writer = csv.DictWriter(sys.stdout, fieldnames=["requests_per_trace", "joint_improvements", "ranking_reversals"],
                            lineterminator="\n")
    writer.writeheader()
    writer.writerows(sensitivity(args.counts))
