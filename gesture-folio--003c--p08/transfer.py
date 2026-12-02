"""Measure the reach of one corrected arrow on completely separate writers."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from evaluate import SHA256, counts, dataset, outcome
from recognizer import fingerprint, recognize, train


def measure(archive):
    training, held_out = dataset(archive)
    before = train(training)
    # Use the same archive-order choice as replay.py. Exclude the entire writer
    # from the transfer measurement, including their other trials and speeds.
    edit = next(row for row in held_out if row["label"] == "arrow"
                and recognize(before, row["points"])["label"] is None)
    after = train(training + [dict(edit, id="review/1")])
    totals = defaultdict(Counter)
    by_speed = defaultdict(Counter)
    transitions = defaultdict(Counter)
    writers = set()
    for row in held_out:
        speed = row["id"].split("/")[2]
        original = outcome(row["label"], recognize(before, row["points"])["label"])
        by_speed[speed][original] += 1
        if row["writer"] == edit["writer"]:
            continue
        writers.add(row["writer"])
        updated = outcome(row["label"], recognize(after, row["points"])["label"])
        totals["before"][original] += 1
        totals["after"][updated] += 1
        if original != updated:
            transitions[row["label"]][f"{original} to {updated}"] += 1
    return {
        "archive_sha256": SHA256, "correction": edit["id"],
        "transfer_writers": sorted(writers), "model_before": fingerprint(before),
        "model_after": fingerprint(after),
        "baseline_by_speed_all_test_writers": {k: counts(v) for k,v in sorted(by_speed.items())},
        "transfer": {k: counts(v) for k,v in totals.items()},
        "changed_outcomes_by_true_class": {k: dict(v) for k,v in sorted(transitions.items())},
        "arrow_limit": [model["classes"]["arrow"]["limit"] for model in (before, after)],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(measure(parser.parse_args().archive), indent=2))
