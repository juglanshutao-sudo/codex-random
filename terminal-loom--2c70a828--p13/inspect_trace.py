"""Locate an emitted byte or the first differing branch in saved loom traces."""
import argparse
import json
from pathlib import Path
import sys


def rows(path):
    events, data = [], bytearray()
    with path.open(encoding="utf8") as f:
        for line_no, line in enumerate(f, 1):
            try:
                event = json.loads(line)
                offset, next_offset = event["offset"], event["next"]
                if type(offset) is not int or type(next_offset) is not int:
                    raise ValueError("noninteger offset")
                source = bytes.fromhex(event["source"])
                chunk = bytes.fromhex(event["emitted"])
                if not source or next_offset < offset + len(source):
                    raise ValueError("not a forward instruction")
                if offset != (events[-1]["next"] if events else 0):
                    raise ValueError("broken offset chain")
                if not isinstance(event["op"], str) or not all(isinstance(event[k], list) for k in ("before", "after")):
                    raise ValueError("invalid opcode/stack")
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"{path.name} line {line_no}: {exc}") from exc
            event["output_start"] = len(data)
            data.extend(chunk)
            event["output_end"] = len(data)
            events.append(event)
    return events, bytes(data)


def locate(events, data, index):
    if not 0 <= index < len(data):
        raise ValueError(f"byte index {index} outside output of {len(data)} bytes")
    branches = []
    for event in events:
        if event["op"] in ("t", "e"):
            branches.append([event["offset"], event["next"]])
        if event["output_start"] <= index < event["output_end"]:
            return {"index": index, "hex": f"{data[index]:02x}", "instruction": event,
                    "branch_route": branches}


def compare(left, right):
    le, lb = left
    re, rb = right
    fork = None
    for a, b in zip(le, re):
        if (a["offset"], a["source"]) != (b["offset"], b["source"]):
            fork = {"kind": "source", "left": a, "right": b}
            break
        if a["next"] != b["next"]:
            fork = {"kind": "branch", "left": a, "right": b}
            break
    if not fork and len(le) != len(re):
        fork = {"kind": "trace_length", "left": len(le), "right": len(re)}
    first = next((i for i, (a, b) in enumerate(zip(lb, rb)) if a != b), min(len(lb), len(rb)))
    differing = first if lb != rb else None
    return {"first_route_divergence": fork, "first_output_difference": differing,
            "left_length": len(lb), "right_length": len(rb),
            "left_producer": locate(le, lb, first) if differing is not None and first < len(lb) else None,
            "right_producer": locate(re, rb, first) if differing is not None and first < len(rb) else None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    q = p.add_mutually_exclusive_group(required=True)
    q.add_argument("--byte", type=int)
    q.add_argument("--compare", type=Path)
    args = p.parse_args()
    try:
        left = rows(args.trace)
        result = compare(left, rows(args.compare)) if args.compare else locate(*left, args.byte)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, ValueError) as exc:
        print(f"trace: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
