"""Reconstruct auditable GSV episodes from receiver streams with optional NMEA source tags."""
import argparse
from collections import Counter
from contextlib import nullcontext
from dataclasses import dataclass, field
from decimal import Decimal
import json
import re
import sys

from nmea_wire import MAX_RECORD, Page, WireError, parse, records, unwrap


@dataclass
class Episode:
    key: tuple
    anchor: Page
    start: int
    timestamp: int | None
    pages: dict = field(default_factory=dict)
    flags: set = field(default_factory=set)
    last: int = 0

    clock_cursor: int | None = None

    def add(self, page, line, stamp, tag):
        versions = self.pages.setdefault(page.number, {})
        if versions:
            self.flags.add("repeated_page")
        if page.number < max(self.pages) and not versions:
            self.flags.add("out_of_order")
        # Wire fields are preserved exactly. Each distinct payload is evidence.
        payload = page.wire.split("*")[0]
        if payload not in versions:
            versions[payload] = {"talker": page.talker, "observations": list(page.rows),
                                 "wire": page.wire, "lines": []}
        versions[payload]["lines"].append(line)
        if tag is not None:
            versions[payload].setdefault("tags", []).append({"line": line, "wire": tag, "receive_ns": stamp})
        self.last = line
        self.clock_cursor = stamp

    def report(self, reason):
        missing = sorted(set(range(1, self.anchor.total + 1)) - self.pages.keys())
        conflicts = sorted(n for n, versions in self.pages.items() if len(versions) > 1)
        pages = [{"number": n, "variants": list(self.pages[n].values())} for n in sorted(self.pages)]
        snapshot = []
        identities = set()
        for page in pages:
            if len(page["variants"]) != 1:
                continue
            variant = page["variants"][0]
            for row in variant["observations"]:
                identity = variant["talker"], row["sv"]
                if identity in identities:
                    self.flags.add("repeated_sv")
                identities.add(identity)
                snapshot.append({"talker": variant["talker"], **row})
        if not missing and not conflicts and len(snapshot) != self.anchor.visible:
            self.flags.add("visible_count_mismatch")
        if conflicts:
            self.flags.add("conflicting_page")
        blockers = self.flags & {"uncertain_boundary", "repeated_sv", "conflicting_page",
                                 "visible_count_mismatch"}
        status = "ambiguous" if blockers else "partial" if missing else "complete"
        return {"type": "episode", "id": self.start, "through": self.last,
                "talker_scope": self.key[0], "signal": self.key[1], "status": status,
                **({"source": self.key[2]} if self.key[2] is not None else {}),
                "start_receive_ns": self.timestamp, "closed_by": reason, "expected_pages": self.anchor.total,
                "advertised_visible": self.anchor.visible, "missing": missing, "conflicts": conflicts,
                "flags": sorted(self.flags), "pages": pages,
                "snapshot": snapshot if status == "complete" else None}


def audit(stream, *, grouping="talker", max_lines=64, span_ns=2_000_000_000):
    active = {}
    counts = Counter(lines=0, accepted=0, rejected=0, ignored=0, complete=0, partial=0, ambiguous=0)

    def close(key, reason):
        report = active.pop(key).report(reason)
        counts[report["status"]] += 1
        return report

    for line, raw in enumerate(records(stream), 1):
        counts["lines"] = line
        for key, episode in list(active.items()):
            if line - episode.start >= max_lines:
                yield close(key, "line_window")
        try:
            if raw is None:
                raise WireError("oversize", f"physical record exceeds {MAX_RECORD} bytes")
            if not raw:
                counts["ignored"] += 1
                continue
            source, stamp, sentence, tag = unwrap(raw)
            for key, episode in list(active.items()):
                if key[2] != source:
                    continue
                if (stamp is None) != (episode.timestamp is None):
                    yield close(key, "clock_mode_change")
                elif stamp is not None and stamp < episode.clock_cursor:
                    yield close(key, "clock_regression")
                elif stamp is not None and stamp - episode.timestamp > span_ns:
                    yield close(key, "receive_window")
                else:
                    episode.clock_cursor = stamp
            page = parse(sentence)
            if page is None:
                counts["ignored"] += 1
                continue
        except WireError as error:
            counts["rejected"] += 1
            yield {"type": "diagnostic", "line": line, "code": error.code, "detail": str(error),
                   "record": raw.decode("ascii", "backslashreplace") if raw is not None else None}
            continue
        counts["accepted"] += 1
        key = (page.talker if grouping == "talker" else "*", page.signal, source)
        current = active.get(key)
        ambiguous = False
        if current:
            if page.number == 1:
                # An identical first page may be another reporting cycle or a retry.
                # A new first after an incomplete cycle may also be a late anchor.
                repeated_start = current.pages.get(1, {}).get(page.wire.split("*")[0])
                same_header = (page.total, page.visible) == (current.anchor.total, current.anchor.visible)
                ambiguous = same_header and len(current.pages) != current.anchor.total
                if ambiguous:
                    current.flags.add("uncertain_boundary")
                if repeated_start:
                    current.flags.add("same_first_payload")
                yield close(key, "first_page")
                current = None
            elif (page.total, page.visible) != (current.anchor.total, current.anchor.visible):
                yield close(key, "header_change")
                current = None
        if current is None:
            current = Episode(key, page, line, stamp)
            if ambiguous:
                current.flags.add("uncertain_boundary")
            if page.number != 1:
                current.flags.add("started_mid_cycle")
            active[key] = current
        current.add(page, line, stamp, tag)
    for key in list(active):
        yield close(key, "end_of_input")
    yield {"type": "summary", "grouping": grouping, "max_lines": max_lines,
           "span_ns": span_ns, **counts}


def seconds_arg(value):
    if not re.fullmatch(r"\d{1,8}(?:\.\d{1,9})?", value):
        raise argparse.ArgumentTypeError("use nonnegative seconds, up to nine fractional digits")
    return int(Decimal(value) * 10**9)


def lines_arg(value):
    try:
        result = int(value)
    except ValueError:
        result = 0
    if not 1 <= result <= 4096:
        raise argparse.ArgumentTypeError("choose 1..4096 physical lines")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", nargs="?", default="-", help="file or - for stdin")
    parser.add_argument("--grouping", choices=("talker", "shared-pages"), default="talker",
                        help="shared-pages requires known cross-talker numbering on one receiver")
    parser.add_argument("--max-lines", type=lines_arg, default=64, help="physical lines per episode (default 64)")
    parser.add_argument("--span-seconds", type=seconds_arg, default=2_000_000_000,
                        help="maximum elapsed receive time (default 2 seconds)")
    parser.add_argument("--strict", action="store_true", help="return 1 for unusable or empty capture")
    args = parser.parse_args(argv)
    try:
        source = nullcontext(sys.stdin.buffer) if args.capture == "-" else open(args.capture, "rb")
        with source as stream:
            for event in audit(stream, grouping=args.grouping, max_lines=args.max_lines, span_ns=args.span_seconds):
                print(json.dumps(event, separators=(",", ":"), allow_nan=False), flush=True)
        return int(args.strict and (not event["accepted"] or bool(event["partial"] + event["ambiguous"] + event["rejected"])))
    except BrokenPipeError:
        return 0
    except OSError as error:
        print(f"sky-sentence: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
