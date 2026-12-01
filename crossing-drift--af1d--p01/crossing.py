"""Compare event locations on identical brackets of a harmonic oscillator."""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import math
import statistics
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, fields
from pathlib import Path

STEPS = (1 / 8, 1 / 16, 1 / 32, 1 / 64)
PHASES = 32
EVENTS = 8
LEVEL = 0.35
SOURCES = ("exact", "verlet", "rk4")
LOCATORS = ("linear", "hermite")


@dataclass(frozen=True)
class Bracket:
    start: float
    step: float
    q0: float
    v0: float
    q1: float
    v1: float

    def position(self, fraction: float) -> float:
        # Hermite basis written around the chord increment for numerical stability.
        u = fraction
        delta = self.q1 - self.q0
        a = self.step * self.v0
        b = self.step * self.v1
        return self.q0 + u * (a + u * (3 * delta - 2 * a - b + u * (a + b - 2 * delta)))

    def crossing(self, level: float, locator: str) -> float:
        if not self.q0 < level <= self.q1:
            raise ValueError("need an upward bracket open on the left and closed on the right")
        if locator not in LOCATORS:
            raise ValueError(f"unknown locator {locator!r}")
        if self.q1 == level:
            return self.start + self.step
        if locator == "linear":
            fraction = (level - self.q0) / (self.q1 - self.q0)
        else:
            low, high = 0.0, 1.0
            for _ in range(52):
                mid = (low + high) / 2
                if self.position(mid) < level:
                    low = mid
                else:
                    high = mid
            fraction = (low + high) / 2
        return self.start + self.step * fraction


def analytic_clock(phase: float, level: float, count: int) -> list[float]:
    first = (math.asin(level) - phase) % math.tau
    if first == 0.0:
        first = math.tau
    return [first + j * math.tau for j in range(count)]


def advance(source: str, q: float, v: float, h: float) -> tuple[float, float]:
    if source == "verlet":
        half_v = v - h * q / 2
        new_q = q + h * half_v
        return new_q, half_v - h * new_q / 2
    if source == "rk4":
        # Classical RK4's stability polynomial for the 2-by-2 oscillator matrix.
        cos_part = 1 - h * h / 2 + h**4 / 24
        sin_part = h - h**3 / 6
        return cos_part * q + sin_part * v, cos_part * v - sin_part * q
    raise ValueError(f"unknown numerical trajectory {source!r}")


def brackets(source: str, phase: float, level: float, step: float, end: float):
    q, v = math.sin(phase), math.cos(phase)
    for n in range(math.ceil(end / step)):
        if source == "exact":
            angle = (n + 1) * step + phase
            new_q, new_v = math.sin(angle), math.cos(angle)
        else:
            new_q, new_v = advance(source, q, v, step)
        if q < level <= new_q:
            yield Bracket(n * step, step, q, v, new_q, new_v)
        q, v = new_q, new_v


@dataclass(frozen=True)
class Observation:
    suite: str
    source: str
    locator: str
    step: float
    phase_id: int
    phase: float
    level: float
    event: int
    reference: float
    status: str
    estimate: float | None
    error: float | None
    bracket_start: float | None
    q0: float | None
    v0: float | None
    q1: float | None
    v1: float | None


def observe(suite: str, source: str, phase_id: int, level: float, step: float,
            count: int = EVENTS) -> list[Observation]:
    phase = math.tau * (phase_id + 0.5) / PHASES
    clock = analytic_clock(phase, level, count)
    end = clock[-1] + math.pi
    found = defaultdict(list)
    for bracket in brackets(source, phase, level, step, end):
        for locator in LOCATORS:
            estimate = bracket.crossing(level, locator)
            if estimate > end:
                continue
            # Associate by time window, so a missed cycle cannot renumber its successors.
            index = math.floor((estimate - clock[0] + math.pi) / math.tau)
            found[locator, index].append((estimate, bracket))
    rows = []
    for locator in LOCATORS:
        for index, ref in enumerate(clock):
            common = (suite, source, locator, step, phase_id, phase, level, index + 1, ref)
            hits = found.pop((locator, index), [])
            if not hits:
                rows.append(Observation(*common, "missing", None, None, None, None, None, None, None))
            for estimate, bracket in hits:
                status = "matched" if len(hits) == 1 else "duplicate"
                rows.append(Observation(*common, status, estimate, estimate - ref,
                                        bracket.start, bracket.q0, bracket.v0, bracket.q1, bracket.v1))
    if found:
        raise RuntimeError(f"observed event outside analytic windows: {list(found)}")
    return rows


def summarize(rows: list[Observation]):
    groups = defaultdict(list)
    for row in rows:
        groups[row.suite, row.source, row.step, row.event, row.locator].append(row)
    summary = []
    for (suite, source, h, event, locator), group in sorted(groups.items()):
        errors = [r.error for r in group if r.status == "matched"]
        summary.append(dict(suite=suite, source=source, step=h, event=event, locator=locator,
                            expected=len({r.phase_id for r in group}), matched=len(errors),
                            missing=sum(r.status == "missing" for r in group),
                            duplicate_rows=sum(r.status == "duplicate" for r in group),
                            mean_signed_error=statistics.mean(errors) if errors else None,
                            median_absolute_error=statistics.median(map(abs, errors)) if errors else None,
                            max_absolute_error=max(map(abs, errors), default=None)))
    return summary


def verdict(summary):
    index = {(r["source"], r["step"], r["locator"]): r for r in summary
             if r["suite"] == "primary" and r["event"] == EVENTS}
    complete = all(r["matched"] == PHASES for r in summary if r["suite"] == "primary")
    comparisons = []
    for source in ("exact", "verlet"):
        for h in (1 / 16, 1 / 32):
            a, b = [index[source, h, loc]["median_absolute_error"] for loc in LOCATORS]
            ratio = a / b if a is not None and b else None
            accepted = ratio is not None and (ratio >= 16 if source == "exact" else 0.5 <= ratio <= 2)
            comparisons.append(dict(source=source, step=h, ratio=ratio, passed=accepted))
    return dict(all_primary_events_matched=complete, comparisons=comparisons,
                supported=complete and all(x["passed"] for x in comparisons))


def write_csv(stream, records, columns):
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)


def run(output: Path) -> None:
    rows = []
    for source in SOURCES:
        suite = "rk4_control" if source == "rk4" else "primary"
        for h in STEPS:
            for j in range(PHASES):
                rows.extend(observe(suite, source, j, LEVEL, h))
    for h in STEPS:
        for j in range(PHASES):
            rows.extend(observe("grazing", "exact", j, 0.9999, h))
    summary = summarize(rows)
    results = verdict(summary)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "observations.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="") as stream:
                write_csv(stream, map(asdict, rows), [f.name for f in fields(Observation)])
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        write_csv(stream, summary, summary[0].keys())
    payload = json.dumps(results, indent=2, allow_nan=False) + "\n"
    (output / "verdict.json").write_text(payload, encoding="utf-8")
    print(payload, end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sweep = sub.add_parser("run", help="reproduce the frozen study and controls")
    sweep.add_argument("--output", type=Path, required=True)
    trace = sub.add_parser("trace", help="print the brackets, times, and signed errors for one phase")
    trace.add_argument("--source", choices=SOURCES, default="verlet")
    trace.add_argument("--phase-id", choices=range(PHASES), type=int, default=0,
                       metavar="0..31")
    trace.add_argument("--level", type=float, default=LEVEL)
    trace.add_argument("--step", type=float, choices=STEPS, default=1 / 16)
    args = parser.parse_args()
    if args.command == "run":
        run(args.output)
    else:
        if not -1 < args.level < 1:
            parser.error("level must be strictly between -1 and 1")
        rows = observe("trace", args.source, args.phase_id, args.level, args.step)
        write_csv(sys.stdout, map(asdict, rows), [f.name for f in fields(Observation)])


if __name__ == "__main__":
    main()
