#!/usr/bin/env python3
"""Replay an arrival-ordered JSON Lines stream or run the registered study."""
import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
from fractions import Fraction
import json
from pathlib import Path
import sys
import tempfile

from model import Event, Weir


class NumberToken(str):
    """Validated fractional/exponent token supplied by the JSON decoder."""


def encode(value):
    # An explicit stack handles every nesting depth accepted by the decoder.
    # Raw fragments are emitted only for syntax and validated number tokens.
    parts = []
    pending = [(False, value)]
    while pending:
        raw, item = pending.pop()
        if raw or isinstance(item, NumberToken):
            parts.append(str(item))
        elif isinstance(item, dict):
            parts.append("{")
            pending.append((True, "}"))
            for i, (key, child) in reversed(list(enumerate(item.items()))):
                pending.append((False, child))
                pending.append((True, json.dumps(key) + ":"))
                if i:
                    pending.append((True, ","))
        elif isinstance(item, list):
            parts.append("[")
            pending.append((True, "]"))
            for i in range(len(item) - 1, -1, -1):
                pending.append((False, item[i]))
                if i:
                    pending.append((True, ","))
        else:
            parts.append(json.dumps(item, ensure_ascii=True, allow_nan=False))
    return "".join(parts)


def write_row(handle, value):
    handle.write(encode(value) + "\n")


@contextmanager
def new_bundle(target):
    target = Path(target)
    if target.exists() or target.is_symlink():
        raise ValueError(f"output already exists: {target}")
    with tempfile.TemporaryDirectory(prefix=".runweir-", dir=target.parent) as work:
        staging = Path(work) / "bundle"
        staging.mkdir()
        yield staging
        if target.exists() or target.is_symlink():
            raise ValueError(f"output already exists: {target}")
        staging.rename(target)


def bad_number(name):
    raise ValueError(f"invalid JSON number {name}")


def read_events(f):
    for number, line in enumerate(f, 1):
        try:
            item = json.loads(line, parse_constant=bad_number, parse_float=NumberToken)
            if not isinstance(item, dict) or set(item) - {"time", "arrival", "value"}:
                raise ValueError("expected object with time, arrival and optional value")
            yield Event(item["time"], item["arrival"], item.get("value"))
        except (KeyError, ValueError, RecursionError) as error:
            raise ValueError(f"line {number}: {error}") from error


class Metrics:
    def __init__(self):
        self.count = self.late = self.peak = self.eof = 0
        self.waits = Counter()

    def report(self):
        published = sum(self.waits.values())
        rank = (95*published + 99)//100
        total = 0
        p95 = None
        for wait in sorted(self.waits):
            total += self.waits[wait]
            if total >= rank:
                p95 = wait
                break
        return dict(events=self.count, late=self.late, published=published,
                    peak=self.peak, eof=self.eof, wait_p95=p95)


def simulate(events, policy, handles=None, edges=()):
    """Record metrics per arrival cohort; windows overlap the overall population."""
    results = {"all": Metrics()}
    results.update({f"after{edge}": Metrics() for edge in edges})
    starts = {}
    last = None

    def groups(seq):
        yield results["all"]
        for edge, first in starts.items():
            if first <= seq < first+64:
                yield results[f"after{edge}"]

    def release(items, at, eof):
        for time, seq, event in items:
            wait = at - event.arrival
            for metrics in groups(seq):
                metrics.waits[wait] += 1
                metrics.eof += int(eof)
            if handles:
                write_row(handles["main"], dict(seq=seq, time=time, arrival=event.arrival,
                          value=event.value, released_at=at, wait=wait, eof=eof))

    for seq, event in enumerate(events, 1):
        try:
            trace, output = policy.push(event)
        except ValueError as error:
            raise ValueError(f"event {seq}: {error}") from error
        last = event.arrival
        for edge in edges:
            if last >= edge and edge not in starts:
                starts[edge] = seq
        for metrics in groups(seq):
            metrics.count += 1
            metrics.late += trace["late"]
            metrics.peak = max(metrics.peak, trace["resident"])
        if handles:
            write_row(handles["trace"], trace)
            if trace["late"]:
                write_row(handles["late"], dict(seq=seq, time=event.time, arrival=last,
                          value=event.value, prior=trace["prior"]))
        release(output, last, False)
    release(policy.finish(), last, True)
    return {group: metrics.report() for group, metrics in results.items()}


def replay(args):
    fixed = args.fixed
    q = Fraction(args.quantile)
    policy = Weir(fixed, args.window, q)
    with new_bundle(args.output) as root, ExitStack() as stack:
        src = sys.stdin if args.input == "-" else stack.enter_context(open(args.input, encoding="utf8"))
        handles = {name: stack.enter_context((root/f"{name}.jsonl").open("w", encoding="utf8"))
                   for name in ("main", "late", "trace")}
        result = simulate(read_events(src), policy, handles)["all"]
        result.update(fixed=fixed, window=None if fixed is not None else args.window,
                      quantile=None if fixed is not None else str(q))
        (root/"summary.json").write_text(json.dumps(result, indent=2) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    replay_cmd = sub.add_parser("replay", help="audit one input stream")
    replay_cmd.add_argument("input", help="JSONL file, or - for stdin")
    replay_cmd.add_argument("output", help="new directory inside an existing parent")
    kind = replay_cmd.add_mutually_exclusive_group()
    kind.add_argument("--fixed", type=int, help="fixed nonnegative safety lag")
    kind.add_argument("--quantile", default=".95", help="adaptive quantile (default .95)")
    replay_cmd.add_argument("--window", type=int, default=64)
    study_cmd = sub.add_parser("study", help="repeat all preregistered paired trials")
    study_cmd.add_argument("output", help="new directory inside an existing parent")
    args = ap.parse_args()
    try:
        if args.command == "replay":
            replay(args)
        else:
            from study import study
            with new_bundle(args.output) as root:
                study(root)
    except (ArithmeticError, OSError, ValueError) as error:
        ap.exit(2, f"runweir: {error}\n")


if __name__ == "__main__":
    main()
