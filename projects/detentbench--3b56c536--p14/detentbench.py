#!/usr/bin/env python3
"""Replay one quadrature encoder at configurable periodic polling rates."""
import argparse
import csv
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass, fields
import json
from pathlib import Path
import re
import sys


# (A << 1) | B, ordered by increasing position under our wiring convention.
RING = (0, 1, 3, 2)
INDEX = {state: index for index, state in enumerate(RING)}


@dataclass(frozen=True)
class Event:
    us: int
    level: int
    # Recipe displacement relative to t=0, independent of contact chatter.
    truth: int | None


@dataclass(frozen=True)
class Sample:
    period_us: int
    phase_us: int
    time_us: int
    previous_us: int
    previous_ab: str
    ab: str
    source_changes: int
    sample_step: int
    diagonal: bool
    observed_edges: int
    reference_edges: int
    truth_edges: int | None


def transition(before, after):
    """One-bit adjacency gives direction. Re-anchor after a diagonal."""
    difference = (INDEX[after] - INDEX[before]) % 4
    return (0, 1, 0, -1)[difference], difference == 2


def detent_parts(edges, resolution):
    whole = (abs(edges) // resolution) * (-1 if edges < 0 else 1)
    return {"whole": whole, "residual_edges": edges - resolution * whole}


def synthesize(recipe, units, resolution, edge_us, bounce_us):
    if edge_us <= 0 or bounce_us < 0 or 2 * bounce_us >= edge_us:
        raise ValueError("use edge-us > 0 and 0 <= 2 * bounce-us < edge-us")
    events = [Event(0, RING[0], 0)]
    position, us = 0, 0
    for move in recipe:
        count = abs(move) * (resolution if units == "detents" else 1)
        direction = 1 if move > 0 else -1
        for _ in range(count):
            old = RING[position % 4]
            position += direction
            us += edge_us
            new = RING[position % 4]
            events.append(Event(us, new, position))
            if bounce_us:
                events.extend((Event(us + bounce_us, old, position),
                               Event(us + 2 * bounce_us, new, position)))
    return events


def read_capture(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != ["time_us", "A", "B"]:
            raise ValueError("capture header must be time_us,A,B")
        events = []
        for row in reader:
            if len(row) != 3 or not re.fullmatch(r"[0-9]+", row[0]):
                raise ValueError(f"line {reader.line_num}: expected integer time_us,A,B")
            us = int(row[0])
            if not events and us != 0:
                raise ValueError("capture needs initial A,B levels at time_us=0")
            if events and us <= events[-1].us:
                raise ValueError(f"line {reader.line_num}: timestamps must increase strictly")
            if row[1] not in ("0", "1") or row[2] not in ("0", "1"):
                raise ValueError(f"line {reader.line_num}: A and B must each be 0 or 1")
            events.append(Event(us, int(row[1] + row[2], 2), None))
    if not events:
        raise ValueError("capture needs initial A,B levels at time_us=0")
    return events


def write_capture(events, file):
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(("time_us", "A", "B"))
    for event in events:
        writer.writerow((event.us, event.level >> 1, event.level & 1))


def sample_times(end, period, phase):
    """Known reset reading at 0. Hold final level to the next scheduled poll."""
    yield 0
    if end:
        time = phase or period
        while time < end:
            yield time
            time += period
        yield time


def analyze(events, period, phase, resolution, write_sample=None):
    index = observed = reference = observed_illegal = reference_illegal = 0
    collapsed = 0
    first = {}
    before_time, before_level = 0, events[0].level
    for sample_count, us in enumerate(sample_times(events[-1].us, period, phase), 1):
        changes = 0
        while index + 1 < len(events) and events[index + 1].us <= us:
            old, new = events[index].level, events[index + 1].level
            advance, bad = transition(old, new)
            reference += advance
            reference_illegal += bad
            changes += old != new
            index += 1

        event = events[index]
        advance, bad = transition(before_level, event.level)
        observed += advance
        observed_illegal += bad
        row = Sample(period, phase, us, before_time, f"{before_level:02b}", f"{event.level:02b}",
                     changes, advance, bad, observed, reference, event.truth)
        if write_sample:
            write_sample(row)
        for label, condition in (("diagonal", bad), ("collapsed", changes >= 2),
                                 ("reference_gap", reference != observed),
                                 ("truth_gap", event.truth is not None and event.truth != observed)):
            if condition and label not in first:
                first[label] = asdict(row)
        collapsed += changes >= 2
        before_time, before_level = us, event.level
    return {
        "period_us": period, "phase_us": phase, "samples": sample_count,
        "last_sample_us": before_time, "observed_edges": observed,
        "observed_detents": detent_parts(observed, resolution),
        "reference_edges": reference, "reference_minus_observed_edges": reference - observed,
        "truth_edges": event.truth,
        "truth_minus_observed_edges": None if event.truth is None else event.truth - observed,
        "sample_diagonals": observed_illegal, "reference_diagonals": reference_illegal,
        "collapsed_intervals": collapsed, "first": first,
    }


def interrupt_run(events, windows):
    """One shared pending latch; apply boundary-time changes before servicing it."""
    index = 1
    level = events[0].level
    observed = reference = coalesced = service_count = 0
    witnesses = []

    def consume(limit, masked):
        nonlocal index, observed, reference, coalesced, service_count, level
        changes = 0
        previous = level
        while index < len(events) and events[index].us <= limit:
            after = events[index].level
            advance, _ = transition(level, after)
            reference += advance
            if after != level:
                changes += 1
                if not masked:
                    observed += advance
                    service_count += 1
            level = after
            index += 1
        if masked and changes:
            advance, _ = transition(previous, level)
            observed += advance
            service_count += 1
            coalesced += changes - 1
        return changes

    for start, end in windows:
        consume(start - 1, False)
        old = level
        changes = consume(end, True)
        witnesses.append(dict(start_us=start, resume_us=end, changes=changes,
                              service_reads=int(changes > 0), before_ab=f"{old:02b}",
                              at_resume_ab=f"{level:02b}", observed_edges=observed,
                              reference_edges=reference))
    consume(events[-1].us, False)
    return dict(observed_edges=observed, reference_edges=reference, truth_edges=events[-1].truth,
                coalesced_changes=coalesced, service_reads=service_count, windows=witnesses)


def blackout(value):
    if not re.fullmatch(r"[0-9]+:[0-9]+", value):
        raise argparse.ArgumentTypeError("expected START:RESUME in integer microseconds")
    start, end = map(int, value.split(":"))
    if start >= end:
        raise argparse.ArgumentTypeError("resume must follow start")
    return start, end


def int_list(value):
    if not re.fullmatch(r"[+-]?[0-9]+(?:,[+-]?[0-9]+)*", value):
        raise argparse.ArgumentTypeError("expected comma-separated integers, e.g. +3,-1")
    return [int(part) for part in value.split(",")]


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Choose synth or capture and use --help for examples and options.")
    modes = parser.add_subparsers(dest="mode", required=True)
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--periods", type=int_list, default=[100, 200, 300, 400], metavar="US,...",
                        help="positive polling periods in microseconds (default 100,200,300,400)")
    shared.add_argument("--phase-us", type=int, default=0,
                        help="poll offset, 0 <= phase < every period (default 0)")
    shared.add_argument("--resolution", type=int, choices=(2, 4), default=4,
                        help="edges per mechanical detent (default 4)")
    shared.add_argument("--blackout", type=blackout, action="append", default=[], metavar="START:RESUME",
                        help="compare a single pending change interrupt during a masked interval (repeatable, µs)")
    shared.add_argument("--samples-out", type=Path, metavar="CSV", help="write every polled trajectory row")
    shared.add_argument("--json", action="store_true", help="print machine-readable report with first interval witnesses")
    synth = modes.add_parser("synth", parents=[shared], help="generate movement with known ground truth")
    synth.add_argument("--moves", type=int_list, default=[3, -1], help="signed recipe (default +3,-1); use --moves=-2,+1 for a leading minus")
    synth.add_argument("--units", choices=("edges", "detents"), default="detents", help="recipe units (default detents)")
    synth.add_argument("--edge-us", type=int, default=100, help="microseconds between intended edges (default 100)")
    synth.add_argument("--bounce-us", type=int, default=0, help="time from contact to rebound, then to settle (0 disables)")
    synth.add_argument("--trace-out", type=Path, metavar="CSV", help="write A/B levels for capture replay")
    capture = modes.add_parser("capture", parents=[shared], help="replay a time_us,A,B CSV with unknown physical truth")
    capture.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    if args.phase_us < 0 or any(p <= args.phase_us for p in args.periods):
        parser.error("each period must be positive and greater than the nonnegative phase-us")
    if len(args.periods) != len(set(args.periods)):
        parser.error("duplicate polling periods")
    args.blackout.sort()
    if any(second[0] <= first[1] for first, second in zip(args.blackout, args.blackout[1:])):
        parser.error("blackout intervals must be disjoint, with distinct service boundaries")
    return args


def report_text(report):
    print(f"Detentbench | {report['source']} | {report['resolution']} edges/detent | {report['duration_us']} us")
    print(f"Reference: signed decode of all {report['input_rows']} input rows. " +
          ("Physical truth unknown." if report["source"] == "capture" else "Truth: signed motion recipe."))
    print(" period  phase  observed  whole  residual  ref-gap  truth-gap  diagonals  collapsed")
    for run in report["runs"]:
        parts = run["observed_detents"]
        truth_gap = run["truth_minus_observed_edges"]
        print(f"{run['period_us']:7} {run['phase_us']:6} {run['observed_edges']:9} {parts['whole']:6} "
              f"{parts['residual_edges']:9} {run['reference_minus_observed_edges']:8} "
              f"{str(truth_gap) if truth_gap is not None else 'unknown':>10} "
              f"{run['sample_diagonals']:10} {run['collapsed_intervals']:10}")
        for label, row in run["first"].items():
            truth = "" if row["truth_edges"] is None else f", truth {row['truth_edges']}"
            print(f"    first {label:13} ({row['previous_us']}, {row['time_us']}] us "
                  f"{row['previous_ab']} -> {row['ab']}, {row['source_changes']} source changes, "
                  f"observed {row['observed_edges']}, ref {row['reference_edges']}{truth}")
    print(f"Direct reference: {run['reference_edges']} edges, {run['reference_diagonals']} diagonals. "
          "Gaps are signed reference or truth minus observed in edges.")


@contextmanager
def outputs():
    """Roll back newly created files if another output or analysis fails."""
    created = []
    try:
        with ExitStack() as stack:
            def create(path):
                file = stack.enter_context(path.open("x", encoding="utf-8", newline=""))
                created.append(path)
                return file
            yield create
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        raise


def main(argv=None):
    args = arguments(argv)
    try:
        paths = [getattr(args, attr, None) for attr in ("path", "trace_out", "samples_out")]
        paths = [path.resolve() for path in paths if path is not None]
        if len(paths) != len(set(paths)):
            raise ValueError("input, trace output and sample output must use distinct paths")
        if args.mode == "synth":
            events = synthesize(args.moves, args.units, args.resolution, args.edge_us, args.bounce_us)
        else:
            events = read_capture(args.path)
        report = {"source": args.mode, "resolution": args.resolution, "duration_us": events[-1].us,
                  "input_rows": len(events), "runs": []}
        with outputs() as create:
            # Exclusive creation protects original captures and existing reports.
            samples_callback = None
            if args.samples_out:
                output = create(args.samples_out)
                writer = csv.DictWriter(output, [f.name for f in fields(Sample)], lineterminator="\n")
                writer.writeheader()
                samples_callback = lambda row: writer.writerow(asdict(row))
            if getattr(args, "trace_out", None):
                output = create(args.trace_out)
                write_capture(events, output)
            for period in args.periods:
                report["runs"].append(analyze(events, period, args.phase_us, args.resolution, samples_callback))
        if args.blackout:
            report["interrupt"] = interrupt_run(events, args.blackout)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            report_text(report)
            if args.blackout:
                irq = report["interrupt"]
                print(f"Single-latch interrupt: {irq['observed_edges']} observed edges, "
                      f"{irq['reference_edges']} reference; {irq['coalesced_changes']} coalesced changes.")
                for window in irq["windows"]:
                    print(f"    {window['start_us']}..{window['resume_us']} us: {window['changes']} changes, "
                          f"{window['service_reads']} service reads; {window['before_ab']} -> {window['at_resume_ab']}.")
    except (ValueError, csv.Error, OSError) as error:
        print(f"detentbench: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
