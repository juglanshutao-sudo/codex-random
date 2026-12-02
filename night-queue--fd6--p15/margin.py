"""Latest feasible starts for a fixed certified route under its supplied windows."""
import argparse
import json
import math

from audit import verify
from model import charge, parse, read_json


def margins(night, plan):
    verify(night, plan)
    targets = {t.id:t for t in night.targets}
    starts = {s["target"]:s["start_s"] for s in plan["timeline"] if s["kind"]=="expose"}
    cutoff = night.seconds
    successor = None
    rows = []
    for name in reversed(plan["route"]):
        target = targets[name]
        if successor is not None:
            cutoff -= math.ceil(charge(target.pointing, successor.pointing) / night.rate)
        candidates = []
        for index,(lo,hi) in enumerate(target.windows):
            latest = min(hi,cutoff) - target.exposure
            if latest >= lo:
                candidates.append((latest,-index))
        latest, negative_index = max(candidates)
        rows.append(dict(target=name, planned_start_s=starts[name], latest_start_s=latest,
                         latest_window_index=-negative_index, start_margin_s=latest-starts[name]))
        cutoff,successor = latest,target
    return rows[::-1]


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest")
    cli.add_argument("witness")
    args=cli.parse_args()
    try:
        print(json.dumps(margins(parse(read_json(args.manifest)),read_json(args.witness)),indent=2))
    except (OSError,ValueError) as error:
        cli.error(str(error))
