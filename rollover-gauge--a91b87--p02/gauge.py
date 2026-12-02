"""Exact modular tick-count feasibility, including optional block totals."""
import argparse
import json
import sys
from pathlib import Path


def local(before, after, modulus, upper):
    """Return (first,last) with stride modulus; None denotes an empty set."""
    residue = (after - before) % modulus
    if residue > upper:
        return None
    return residue, residue + ((upper - residue) // modulus) * modulus


def constrain(choices, modulus, total):
    """Intersect product of progressions with an exact sum; project onto each axis."""
    empty = [None] * len(choices)
    if any(choice is None for choice in choices):
        return empty
    remaining = total - sum(low for low, high in choices)
    capacity = sum(high - low for low, high in choices)
    if remaining < 0 or remaining > capacity or remaining % modulus:
        return empty
    marginals = []
    for low, high in choices:
        room = high - low
        minimum = low + max(0, remaining - (capacity - room))
        maximum = low + min(room, remaining)
        marginals.append((minimum, maximum))
    return marginals


def classify(choice):
    if choice is None:
        return "inconsistent"
    return "unique" if choice[0] == choice[1] else "ambiguous"


def describe(choice, modulus):
    if choice is None:
        return {"status": "inconsistent", "count": 0}
    low, high = choice
    return {"status": classify(choice), "first": low, "last": high,
            "stride": modulus, "count": 1 + (high - low) // modulus}


def integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def joint_status(options):
    if any(option is None for option in options):
        return "inconsistent"
    return "ambiguous" if any(a != b for a, b in options) else "unique"


def checkpoint_projection(spec, readings, choices, report):
    checkpoints = spec["checkpoints"]
    if not isinstance(checkpoints, list):
        raise ValueError("checkpoints must be a list")
    times = {row["minute"]: i for i, row in enumerate(readings)}
    last_index = len(choices)
    endpoints = [(0, 0)]
    for checkpoint in checkpoints:
        if not isinstance(checkpoint, dict):
            raise ValueError("each checkpoint must be an object")
        minute = integer(checkpoint.get("minute"), "checkpoint minute")
        count = integer(checkpoint.get("total_since_start"), "checkpoint total_since_start")
        index = times.get(minute)
        if index is None or not endpoints[-1][0] < index < last_index:
            raise ValueError("checkpoint minutes must be increasing, interior reading times; use total_ticks for the end")
        endpoints.append((index, count))
    final_total = None
    if "total_ticks" in spec:
        final_total = integer(spec["total_ticks"], "total_ticks")
        report["total_ticks"] = final_total
    endpoints.append((last_index, final_total))
    blocks, marginals = [], []
    for (start, previous), (end, total) in zip(endpoints, endpoints[1:]):
        block = choices[start:end]
        block_ticks = None
        if total is not None:
            block_ticks = total - previous
            block = constrain(block, report["modulus"], block_ticks)
        blocks.append({"from_minute": readings[start]["minute"],
                       "to_minute": readings[end]["minute"], "block_ticks": block_ticks,
                       "status": joint_status(block)})
        marginals.extend(block)
    status = joint_status(marginals)
    report["joint_status"] = status
    report["checkpoint_blocks"] = blocks
    # A failed block leaves no complete trajectory satisfying ALL inputs.
    if status == "inconsistent":
        marginals = [None] * len(choices)
    for row, option in zip(report["intervals"], marginals):
        row["anchored"] = describe(option, report["modulus"])
    report["joint_constraint"] = "In each block with block_ticks, selected interval values must sum to that count."


def analyze(spec):
    if not isinstance(spec, dict):
        raise ValueError("input must be a JSON object")
    for key in ("modulus", "max_ticks_per_minute", "readings"):
        if key not in spec:
            raise ValueError(f"missing {key}")
    modulus = integer(spec["modulus"], "modulus", 2)
    rate = integer(spec["max_ticks_per_minute"], "max_ticks_per_minute")
    readings = spec["readings"]
    if not isinstance(readings, list) or len(readings) < 2:
        raise ValueError("readings must contain at least two entries")
    previous = None
    choices, rows = [], []
    for i, obs in enumerate(readings):
        if not isinstance(obs, dict):
            raise ValueError(f"reading {i} must be an object")
        time = integer(obs.get("minute"), f"minute at reading {i}")
        value = integer(obs.get("reading"), f"reading at index {i}")
        epoch = obs.get("epoch", "default")
        if not isinstance(epoch, str) or not epoch:
            raise ValueError(f"epoch at reading {i} must be a nonempty string")
        if value >= modulus:
            raise ValueError(f"reading {i} outside [0, modulus)")
        if previous is not None:
            last_time, last_value, last_epoch = previous
            if time <= last_time:
                raise ValueError(f"minute {i} must strictly increase")
            if last_epoch != epoch:
                raise ValueError(f"epoch changes at reading {i}; analyze each continuous epoch separately")
            upper = rate * (time - last_time)
            choice = local(last_value, value, modulus, upper)
            choices.append(choice)
            rows.append({"from_minute": last_time, "to_minute": time,
                         "upper_ticks": upper, "local": describe(choice, modulus)})
        previous = time, value, epoch
    report = {"modulus": modulus, "intervals": rows}
    if "checkpoints" in spec:
        checkpoint_projection(spec, readings, choices, report)
    elif "total_ticks" in spec:
        total = integer(spec["total_ticks"], "total_ticks")
        constrained = constrain(choices, modulus, total)
        for row, choice in zip(rows, constrained):
            row["anchored"] = describe(choice, modulus)
        report["total_ticks"] = total
        report["joint_constraint"] = "Choose one anchored value per interval with sum equal to total_ticks."
    return report


def main():
    parser = argparse.ArgumentParser(description="Recover feasible tick counts between modular meter readings.")
    parser.add_argument("file", nargs="?", help="input JSON (default: standard input)")
    args = parser.parse_args()
    try:
        raw = Path(args.file).read_text(encoding="utf8") if args.file else sys.stdin.read()
        print(json.dumps(analyze(json.loads(raw)), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"input error: {exc}\n")


if __name__ == "__main__":
    main()
