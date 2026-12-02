"""Hand-scheduled four-arrival example; no general simulator."""
import json
a = [0, 30, 60, 90]
setup = 100
per_record = 10

def example(groups):
    acknowledgments = []
    for start, members in groups:
        finish = start + setup + per_record * len(members)
        acknowledgments.extend(finish - a[i] for i in members)
    return {"flushes": len(groups), "latencies_us": acknowledgments,
            "worst_us": max(acknowledgments)}

print(json.dumps({"arrivals_us": a, "setup_us": setup, "per_record_us": per_record,
    "count4": example([(90, [0, 1, 2, 3])]),
    "deadline60_count4": example([(60, [0, 1, 2]), (190, [3])])
}, indent=2))
