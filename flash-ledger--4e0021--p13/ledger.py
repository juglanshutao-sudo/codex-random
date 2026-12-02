#!/usr/bin/env python3
"""Qualify a simulated circular NOR journal, recreate a power cut or decode its image."""
import argparse
from contextlib import contextmanager
from collections import Counter
import csv
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from journal import Geometry, Nor, mount, payload_bytes, plan, recover

POLICIES = ("commit-last", "publish-first")
FIELDS = ("append", "cut", "operation", "address", "prefix_bytes", "call_bytes",
          "acknowledged", "before", "after", "observed", "ok")
WINDOWS = ("before", "after", "observed")


def load_trace(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or set(doc) != {"geometry", "events"}:
        raise ValueError("trace must contain geometry and events")
    opts = doc["geometry"]
    if not isinstance(opts, dict) or set(opts) != {"sectors", "slots", "unit", "retain"}:
        raise ValueError("geometry requires exactly sectors, slots, retain and unit")
    geometry = Geometry(**opts)
    events = doc["events"]
    if not isinstance(events, list) or not events:
        raise ValueError("events must be a nonempty array of UTF-8 strings")
    for i, event in enumerate(events, 1):
        try:
            payload_bytes(event)
        except ValueError as exc:
            raise ValueError(f"event {i}: {exc}") from exc
    return geometry, events


def oracle(events, count, retain):
    """Application-only history. Ignores record encoding, sectors and mount state."""
    start = max(0, count - retain)
    return [(i + 1, events[i]) for i in range(start, count)]


@dataclass
class Cut:
    row: dict
    image: bytes


def cuts(media, events, append, adapter):
    before = oracle(events, append - 1, media.g.retain)
    after = oracle(events, append, media.g.retain)
    count = 0

    def observe(image, kind, address, prefix, size, ack=False):
        actual = recover(Nor(media.g, image))
        valid = actual == after or (not ack and actual == before)
        row = dict(append=append, cut=count, operation=kind, address=address,
                   prefix_bytes=prefix, call_bytes=size,
                   acknowledged=append if ack else append - 1,
                   before=before, after=after, observed=actual, ok=valid)
        return Cut(row, bytes(image))

    yield observe(media.data, "begin", None, 0, 0)
    for op in plan(media, events[append - 1], adapter):
        for prefix in range(1, len(op.data) + 1):
            count += 1
            branch = Nor(media.g, media.data)
            branch.apply(op, prefix)
            yield observe(branch.data, op.label, op.address, prefix, len(op.data))
        media.apply(op)
    count += 1
    yield observe(media.data, "ack", None, 0, 0, True)


def summary_print(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


@contextmanager
def staged_output(destination, mode, **options):
    with tempfile.NamedTemporaryFile(mode=mode, delete=False, dir=destination.parent,
                                     prefix=".ledger-", **options) as handle:
        temporary = Path(handle.name)
        try:
            yield handle
            handle.close()
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)


def sweep(g, events, args):
    counts = Counter()
    failures = Counter()
    first = None
    media = Nor(g)
    with staged_output(args.output, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS, lineterminator="\n")
        writer.writeheader()
        for append in range(1, len(events) + 1):
            for cut in cuts(media, events, append, args.adapter):
                row = cut.row
                counts[row["operation"]] += 1
                if not row["ok"]:
                    failures[row["operation"]] += 1
                    if first is None:
                        first = cut
                cells = row.copy()
                for key in WINDOWS:
                    cells[key] = json.dumps(row[key], ensure_ascii=False, separators=(",", ":"))
                writer.writerow(cells)
    summary_print(dict(adapter=args.adapter, geometry=vars(g), events=len(events),
                       rows=sum(counts.values()), violations=sum(failures.values()),
                       by_operation=dict(counts), violations_by_operation=dict(failures),
                       first_failure=first.row if first else None))
    return int(first is not None)


def replay(g, events, args):
    if not 1 <= args.append <= len(events) or args.cut < 0:
        raise ValueError(f"append must be 1..{len(events)} and cut must be nonnegative")
    media = Nor(g)
    for text in events[:args.append - 1]:
        for op in plan(media, text, args.adapter):
            media.apply(op)
    for cut in cuts(media, events, args.append, args.adapter):
        if cut.row["cut"] == args.cut:
            if args.image:
                with staged_output(args.image, "wb") as handle:
                    handle.write(cut.image)
            summary_print(dict(**cut.row, sha256=hashlib.sha256(cut.image).hexdigest()))
            return int(not cut.row["ok"])
    raise ValueError(f"append {args.append} has cut indices 0..{cut.row['cut']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd, description in (("sweep", "enumerate cuts and save the fault matrix"),
                             ("replay", "reconstruct one cut and optionally save its image"),
                             ("recover", "reboot from an exported raw image")):
        action = sub.add_parser(cmd, help=description)
        action.add_argument("trace", type=Path, help="JSON trace (includes geometry)")
        if cmd in ("sweep", "replay"):
            action.add_argument("--adapter", choices=POLICIES, default=POLICIES[0])
        if cmd == "sweep":
            action.add_argument("--output", type=Path, required=True, help="destination CSV")
        elif cmd == "replay":
            action.add_argument("--append", type=int, required=True, help="1-based event number")
            action.add_argument("--cut", type=int, required=True, help="0-based index in append")
            action.add_argument("--image", type=Path, help="destination raw image")
        else:
            action.add_argument("image", type=Path, help="raw image with matching geometry")
    args = parser.parse_args(argv)
    try:
        g, events = load_trace(args.trace)
        for field in ("output", "image"):
            path = getattr(args, field, None)
            if args.command != "recover" and path and path.exists() and path.samefile(args.trace):
                raise ValueError("destination points to the input trace")
        if args.command == "sweep":
            return sweep(g, events, args)
        if args.command == "replay":
            return replay(g, events, args)
        media = Nor(g, args.image.read_bytes())
        state = mount(media)
        summary_print(dict(sector=state.sector if state.sector >= 0 else None,
                           generation=state.generation, records=recover(media)))
        return 0
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
