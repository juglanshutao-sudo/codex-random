"""Compile, align two different machines, or replay just the integer machine."""
import argparse
import json
import sys
from pathlib import Path

import audit
import counter
import machine


def emit(kind, **fields):
    print(json.dumps({"event": kind, **fields}, ensure_ascii=False))


def snapshot(code, state):
    label, a, b = state
    return {"pc": label, "line": code[label].line, "A": a, "B": b}


def compare(code, sym, table, args):
    state = (next(iter(code)), args.a, args.b)
    n = counter.initial(sym, state, args.bits)
    decode = counter.decoder(sym)
    steps = micros = 0
    boundary = {}
    while True:
        boundary = dict(step=steps, micro=micros, integer=n, **snapshot(code, state))
        emit("boundary", **boundary)
        expected = counter.step(code, state)
        if expected is None:
            pending = machine.transition(table, n)
            if pending is None:
                emit("halt", **boundary)
                return 0
            rule, successor = pending
            emit("mismatch", reason="target can run at source HALT", last_boundary=boundary,
                 pending={"rule": rule, "before": n, "after": audit.integer_field(successor), "executed": False})
            return 1
        if steps == args.steps:
            emit("limit", cause="source_steps", last_boundary=boundary, integer=n)
            return 3
        while True:
            result = machine.transition(table, n)
            if result is None:
                emit("mismatch", reason="target halted early", micro=micros, integer=n,
                     expected=snapshot(code, expected), last_boundary=boundary)
                return 1
            rule, after = result
            reason = None
            if micros == args.micro:
                reason = "micro_steps"
            elif after.bit_length() > args.bits:
                reason = "integer_bits"
            if reason:
                emit("limit", cause=reason, micro=micros, pending_rule=rule,
                     integer=n, last_boundary=boundary)
                return 3
            micros += 1
            phase, observed = decode(after)
            emit("fraction", micro=micros, rule=rule, before=n, after=after, phase=phase)
            n = after
            if phase == "jump":
                continue
            if phase != "source" or observed != expected:
                emit("mismatch", reason="different instruction boundary", micro=micros,
                     integer=n, expected=snapshot(code, expected), observed=observed,
                     phase=phase, last_boundary=boundary)
                return 1
            state = expected
            steps += 1
            break


def raw(table, n, micro, bits):
    if n < 1 or n.bit_length() > bits:
        raise ValueError("initial integer must be positive and fit bit budget")
    emit("start", integer=n)
    for tick in range(micro + 1):
        result = machine.transition(table, n)
        if result is None:
            emit("halt", micro=tick, integer=n)
            return 0
        rule, after = result
        if tick == micro or after.bit_length() > bits:
            reason = "micro_steps" if tick == micro else "integer_bits"
            emit("limit", cause=reason, micro=tick, integer=n, pending_rule=rule)
            return 3
        emit("fraction", micro=tick + 1, rule=rule, before=n, after=after)
        n = after


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("compile", help="print ordered fractions")
    build.add_argument("source", type=Path)
    build.add_argument("--symbols", type=Path, help="save symbol map as JSON")
    align = sub.add_parser("compare", help="compare source and integer-machine boundaries")
    align.add_argument("source", type=Path)
    align.add_argument("fractions", type=Path)
    align.add_argument("--a", type=int, default=3)
    align.add_argument("--b", type=int, default=1)
    align.add_argument("--steps", type=int, default=100, help="source instruction budget")
    verify = sub.add_parser("audit", help="check all legal control phases and nonnegative counters")
    verify.add_argument("source", type=Path)
    verify.add_argument("fractions", type=Path)
    replay = sub.add_parser("raw", help="run a fraction file on one positive integer")
    replay.add_argument("fractions", type=Path)
    replay.add_argument("integer", type=int)
    for cmd in (align, replay):
        cmd.add_argument("--micro", type=int, default=200, help="fraction application budget")
        cmd.add_argument("--bits", type=int, default=4096, help="maximum state bit length (1..8192)")
    args = parser.parse_args(argv)
    try:
        if args.command in ("compare", "raw"):
            if not 1 <= args.bits <= 8192 or args.micro < 0 or getattr(args, "steps", 0) < 0:
                raise ValueError("bits must be 1..8192 and step budgets must be nonnegative")
        if args.command != "compile":
            table = machine.load(args.fractions.read_text(encoding="utf-8"))
            if args.command == "raw":
                return raw(table, args.integer, args.micro, args.bits)
        code = counter.parse(args.source.read_text(encoding="utf-8"))
        sym = counter.symbols(code)
        if args.command == "audit":
            for row in audit.check(code, sym, table):
                print(json.dumps(row, ensure_ascii=False))
                if row["event"] == "counterexample":
                    return 1
            return 0
        if args.command == "compare":
            return compare(code, sym, table, args)
        if args.symbols:
            args.symbols.write_text(json.dumps(sym, indent=2) + "\n", encoding="utf-8")
        sys.stdout.write(counter.compile_text(code, sym))
        return 0
    except (ValueError, OSError) as error:
        print(f"courier: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
