#!/usr/bin/env python3
"""Audit an exported trace from a separate input program without loading the VM."""
import argparse
import json
from pathlib import Path
from oracle import BadInstruction, Model


class AuditError(AssertionError):
    """The reported value is inconsistent with independent replay."""


def match(expected, actual, path):
    """Report the first mismatching element. JSON booleans differ from integers."""
    if type(expected) is type(actual):
        if isinstance(expected, dict):
            if expected.keys() == actual.keys():
                for k, v in expected.items():
                    match(v, actual[k], f"{path}.{k}")
                return
        elif isinstance(expected, list):
            if len(expected) != len(actual):
                raise AuditError(f"{path}: expected {len(expected)} entries, saw {len(actual)}")
            for i, (v, a) in enumerate(zip(expected, actual)):
                match(v, a, f"{path}[{i}]")
            return
        elif expected == actual:
            return
    raise AuditError(f"{path}: expected {expected!r}, saw {actual!r}")


class TraceOracle(Model):
    """Predict layout from stable IDs. Old space exists only as an ID/address map."""
    def __init__(self, capacity):
        super().__init__(capacity)
        self.locations = {}
        self.base = 0
        self.reason = None
        self.collections = []
        self.gc_count = 0
        self.event_count = 0

    def sweep(self, pending=()):
        dest_base = self.capacity - self.base
        scan = free = dest_base
        order, destinations, moves = [], {}, []
        events = [dict(kind="start", scan=scan, free=free)]

        def visit(obj, source):
            nonlocal free
            if not isinstance(obj, str):
                return
            old = self.locations[obj]
            if obj in destinations:
                events.append(dict(kind="reuse", scan=scan, free=free,
                                   source=source, old=old, new=destinations[obj]))
                return
            start = free
            width = 1 + len(self.table[obj])
            free += width
            destinations[obj] = start
            order.append(obj)
            move = dict(old=old, new=start, words=width)
            moves.append(move)
            events.append(dict(kind="copy", scan=scan, free=free, source=source, **move))

        for key in sorted(self.names):
            visit(self.names[key], f"root {key}")
        for i, val in enumerate(pending):
            visit(val, f"argument {i}")
        # FIFO order is logical discovery order; there are no scan-address reads.
        for obj in order:
            start = destinations[obj]
            for i, val in enumerate(self.table[obj]):
                visit(val, f"@{start}.{i}")
            scan = start + 1 + len(self.table[obj])
            events.append(dict(kind="scanned", scan=scan, free=free, object=start))

        self.collections.append(dict(reason=self.reason, old_base=self.base, new_base=dest_base,
                                     used_before=self.occupied(), live=free - dest_base,
                                     moves=moves, events=events))
        self.base = dest_base
        self.locations = destinations
        self.gc_count += 1
        self.event_count += len(events)
        super().sweep(pending)

    def check_step(self, tokens, row, line):
        prefix = f"line {line}"
        self.collections = []
        self.reason = "explicit" if tokens[0] == "gc" else "allocation"
        try:
            result = self.execute(tokens)
        except BadInstruction:
            error = row.get("error")
            if not isinstance(error, str) or not error or "result" in row:
                raise AuditError(f"{prefix}: expected an instruction error")
        else:
            if tokens[0] == "alloc":
                self.locations[result] = self.base + self.occupied() - len(self.table[result]) - 1
            if isinstance(result, str):
                result = f"@{self.locations[result]}"
            if "result" not in row or "error" in row:
                raise AuditError(f"{prefix}: expected a successful instruction")
            match(result, row["result"], f"{prefix}.result")
        roots = {k: f"@{self.locations[v]}" for k, v in self.names.items()}
        match(roots, row.get("roots"), f"{prefix}.roots")
        match("B" if self.base else "A", row.get("space"), f"{prefix}.space")
        match(self.occupied(), row.get("used"), f"{prefix}.used")
        match(self.collections, row.get("collections"), f"{prefix}.collections")

    def counts(self):
        return dict(collections=self.gc_count, events=self.event_count)


def audit_report(program, report, capacity=20, keep_going=False):
    if not isinstance(report, dict) or not isinstance(report.get("steps"), list):
        raise AuditError("expected a report with a steps array")
    if type(capacity) is not int or capacity < 1:
        raise AuditError("capacity must be positive")
    match(capacity, report.get("capacity"), "capacity")
    model = TraceOracle(capacity)
    step_count = 0
    for line, raw in enumerate(program.splitlines(), 1):
        instruction = raw.partition("#")[0].strip()
        if not instruction:
            continue
        if step_count >= len(report["steps"]):
            raise AuditError(f"line {line}: missing step")
        row = report["steps"][step_count]
        if not isinstance(row, dict):
            raise AuditError(f"line {line}: malformed step")
        match(line, row.get("line"), "step line")
        match(instruction, row.get("instruction"), f"line {line}.instruction")
        model.check_step(instruction.split(), row, line)
        step_count += 1
        if "error" in row and not keep_going:
            break
    match(step_count, len(report["steps"]), "step count")
    match(model.graph(), report.get("graph"), "final graph")
    if "audit" in report:
        match(model.counts(), report["audit"], "audit counts")
    return dict(steps=step_count, **model.counts())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path, help="original input .heap file")
    parser.add_argument("trace", type=Path, help="the --json output to verify")
    parser.add_argument("--capacity", type=int, default=20, help="original semispace size")
    parser.add_argument("--keep-going", action="store_true", help="expect original run to continue after errors")
    args = parser.parse_args()
    try:
        program = args.program.read_text(encoding="utf-8")
        trace = json.loads(args.trace.read_text(encoding="utf-8"))
        counts = audit_report(program, trace, args.capacity, args.keep_going)
    except (AuditError, OSError, ValueError) as exc:
        parser.exit(2, f"audit: {exc}\n")
    print(f"Verified. Instructions {counts['steps']} · collections {counts['collections']} · events {counts['events']}.")


if __name__ == "__main__":
    main()
