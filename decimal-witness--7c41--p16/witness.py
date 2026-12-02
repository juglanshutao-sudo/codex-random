"""Deterministic decimal program runner and receipt verifier (Python standard library)."""
import argparse
from decimal import Context, Decimal, DecimalException, InvalidOperation
import decimal
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile


class ProgramError(ValueError):
    pass


ROUNDING = {name[6:].lower(): getattr(decimal, name)
            for name in dir(decimal) if name.startswith("ROUND_")}
SIGNALS = {signal.__name__: signal for signal in Context().flags}
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
NUMBER = re.compile(r"[+-]?(?:(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[+-]?[0-9]+)?|inf(?:inity)?|s?nan[0-9]*)", re.I)
OPS = {"load": (None, 1), "plus": ("plus", 1), "add": ("add", 2),
       "sub": ("subtract", 2), "mul": ("multiply", 2), "div": ("divide", 2),
       "quantize": ("quantize", 2), "fma": ("fma", 3)}
FORMAT = "decimal-witness/1"


def defaults():
    return {"prec": 28, "rounding": "half_even", "Emin": -999999, "Emax": 999999,
            "traps": [], "clamp": 0}


def signal_names(names):
    if not isinstance(names, list) or any(not isinstance(n, str) or n not in SIGNALS for n in names):
        raise ProgramError("unknown decimal signal; choose from " + ", ".join(sorted(SIGNALS)))
    return sorted(set(names))


def configuration(overrides):
    cfg = defaults()
    if not isinstance(overrides, dict) or set(overrides) - set(cfg):
        raise ProgramError("context must be an object using " + ", ".join(cfg))
    cfg.update(overrides)
    if not isinstance(cfg["rounding"], str) or cfg["rounding"] not in ROUNDING:
        raise ProgramError("rounding must be one of " + ", ".join(sorted(ROUNDING)))
    for k in ("prec", "Emin", "Emax", "clamp"):
        if type(cfg[k]) is not int:
            raise ProgramError(f"{k} requires an integer")
    cfg["traps"] = signal_names(cfg["traps"])
    try:
        ctx = Context(**{k: cfg[k] for k in ("prec", "Emin", "Emax", "clamp")},
                      rounding=ROUNDING[cfg["rounding"]], traps=[SIGNALS[n] for n in cfg["traps"]],
                      capitals=1, flags=[])
    except (ValueError, OverflowError) as exc:
        raise ProgramError(str(exc)) from exc
    return cfg, ctx


def literal(token):
    if not NUMBER.fullmatch(token):
        raise ProgramError(f"expected decimal literal or $register, got {token!r}")
    try:
        return Decimal(token, context=Context(traps=[InvalidOperation]))
    except DecimalException as exc:
        raise ProgramError(f"invalid decimal literal {token!r}") from exc


def describe(value):
    parts = value.as_tuple()
    # Decimal.__str__ consults the process context's capitals field.
    return {"text": str(value).upper().replace("INFINITY","Infinity").replace("SNAN","sNaN").replace("NAN","NaN"),
            "sign": parts.sign, "digits": "".join(map(str, parts.digits)),
            "exponent": parts.exponent, "quantum": f"1E{parts.exponent:+d}" if value.is_finite() else None}


def change_settings(cfg, fields):
    updates = {}
    for field in fields:
        key, eq, value = field.partition("=")
        if not eq or key not in ("rounding", "prec", "Emin", "Emax", "clamp") or key in updates:
            raise ProgramError(f"invalid or duplicate context assignment {field!r}")
        if key != "rounding":
            if not re.fullmatch(r"[+-]?[0-9]+", value):
                raise ProgramError(f"{key} requires an integer")
            value = int(value)
        updates[key] = value
    return configuration({**cfg, **updates})


def parse(source):
    if not isinstance(source, str):
        raise ProgramError("program must be UTF-8 text")
    instructions = []
    for line, raw in enumerate(source.splitlines(), 1):
        code = raw.split("#", 1)[0].strip()
        if not code:
            continue
        parts = code.split()
        cmd, args = parts[0], parts[1:]
        try:
            dest = None
            if len(args) >= 2 and args[0] == "=":
                if not IDENT.fullmatch(cmd):
                    raise ProgramError("invalid destination register")
                dest, cmd, args = cmd, args[1], args[2:]
                if cmd not in OPS or len(args) != OPS[cmd][1]:
                    raise ProgramError(f"unknown operation or wrong operand count for {cmd!r}")
                for token in args:
                    if token.startswith("$") and IDENT.fullmatch(token[1:]):
                        continue
                    literal(token)
            elif cmd == "clear":
                signal_names(args)
            elif cmd == "flags" and not args:
                pass
            elif cmd == "context" and args:
                change_settings(defaults(), args)
            elif cmd == "trap" and args:
                if any(x[0] not in "+-" for x in args):
                    raise ProgramError("trap needs +Signal or -Signal")
                signal_names([x[1:] for x in args])
            else:
                raise ProgramError("expected 'register = operation operands', context, trap, flags, or clear")
        except (ProgramError, ValueError) as exc:
            raise ProgramError(f"line {line}: {exc}") from exc
        instructions.append((line, code, dest, cmd, args))
    return instructions


# Omitted execution context uses defaults. Explicit JSON null is malformed.
_DEFAULT_CONTEXT = object()


def execute(source, initial=_DEFAULT_CONTEXT):
    cfg, ctx = configuration({} if initial is _DEFAULT_CONTEXT else initial)
    registers, sticky, steps = {}, set(), []
    for line, code, dest, cmd, args in parse(source):
        entry = {"line": line, "source": code, "op": cmd, "dest": dest, "operands": [],
                 "before": sorted(sticky), "raised": [], "result": None, "trap": None}
        if dest is None:
            if cmd == "clear":
                sticky.difference_update(set(args) if args else sticky.copy())
            elif cmd == "context":
                cfg, ctx = change_settings(cfg, args)
            elif cmd == "trap":
                enabled = set(cfg["traps"])
                for token in args:
                    if token.startswith("+"):
                        enabled.add(token[1:])
                    else:
                        enabled.discard(token[1:])
                cfg, ctx = configuration({**cfg, "traps": sorted(enabled)})
        else:
            values = []
            entry["previous"] = None
            if dest in registers:
                old, writer = registers[dest]
                entry["previous"] = {"value": describe(old), "line": writer}
            for token in args:
                if token.startswith("$"):
                    reg = token[1:]
                    if reg not in registers:
                        raise ProgramError(f"line {line}: unknown register {reg!r}")
                    value, writer = registers[reg]
                else:
                    value, writer = literal(token), None
                values.append(value)
                entry["operands"].append({"token": token, "line": writer, "value": describe(value)})
            # One arithmetic invocation per instruction. Its flags are local even if already sticky.
            ctx.clear_flags()
            try:
                method = OPS[cmd][0]
                value = values[0] if method is None else getattr(ctx, method)(*values)
            except DecimalException as exc:
                entry["trap"] = type(exc).__name__
            else:
                registers[dest] = value, line
                entry["result"] = describe(value)
            entry["raised"] = sorted(signal.__name__ for signal, active in ctx.flags.items() if active)
            sticky.update(entry["raised"])
        entry.update(context=cfg, sticky=sorted(sticky))
        steps.append(entry)
        if entry["trap"]:
            break
    return {"status": "trapped" if steps and steps[-1]["trap"] else "complete", "steps": steps,
            "registers": {k: {"line": line, "value": describe(v)} for k, (v, line) in registers.items()},
            "context": cfg, "sticky": sorted(sticky)}


def compare(source, left, right):
    reports = [execute(source, profile) for profile in (left, right)]
    maps = [{s["line"]: s for s in r["steps"]} for r in reports]
    diffs = []
    for line in sorted(set(maps[0]) | set(maps[1])):
        views = []
        for m in maps:
            step = m.get(line)
            views.append({k: step[k] for k in ("result","raised","sticky","trap")} if step else None)
        if views[0] != views[1]:
            diffs.append({"line":line, "source":(maps[0].get(line) or maps[1][line])["source"],
                          "left":views[0], "right":views[1]})
    return {"first_difference":diffs[0]["line"] if diffs else None, "differences":diffs,
            "left_status":reports[0]["status"], "right_status":reports[1]["status"]}


def first_difference(expected, actual, path=()):
    """Locate the first structural or type-sensitive difference in report order."""
    if type(expected) is not type(actual):
        pass
    elif isinstance(expected, dict):
        for key, value in expected.items():
            if key not in actual:
                return (*path, key), "missing field"
            mismatch = first_difference(value, actual[key], (*path, key))
            if mismatch:
                return mismatch
        for key in actual:
            if key not in expected:
                return (*path, key), "unexpected field"
        return None
    elif isinstance(expected, list):
        for i, (value, stored) in enumerate(zip(expected, actual)):
            mismatch = first_difference(value, stored, (*path, i))
            if mismatch:
                return mismatch
        if len(expected) != len(actual):
            i = min(len(expected), len(actual))
            return (*path, i), "missing item" if i == len(actual) else "unexpected item"
        return None
    elif expected == actual:
        return None

    def preview(value):
        if isinstance(value, (list, dict)):
            return f"{type(value).__name__} with {len(value)} entries"
        return json.dumps(value, ensure_ascii=True)[:120]

    return path, f"expected {preview(expected)}, got {preview(actual)}"


def read_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ProgramError(f"duplicate JSON key {key!r}")
            obj[key] = value
        return obj
    def invalid_constant(token):
        raise ProgramError(f"invalid JSON constant {token}")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=invalid_constant)


def save_receipt(path, receipt):
    # Same-directory temporary permits atomic publication on the destination filesystem.
    temp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
            json.dump(receipt, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def replay(path):
    doc = read_json(path)
    if not isinstance(doc, dict) or set(doc) != {"format","source","initial","report"} or doc["format"] != FORMAT:
        raise ProgramError("unknown or incomplete receipt")
    report = execute(doc["source"], doc["initial"])
    diff = first_difference(report, doc["report"])
    if diff:
        parts, detail = diff
        pointer = "/report" + "".join("/" + str(k).replace("~","~0").replace("/","~1") for k in parts)
        location = ""
        if len(parts) >= 2 and parts[0] == "steps" and parts[1] < len(report["steps"]):
            line = report["steps"][parts[1]]["line"]
            location = f" (source line {line})"
        raise ProgramError(f"receipt differs at {pointer}{location}: {detail}")
    return report


def signal_history(report, signal):
    events = []
    for step in report["steps"]:
        before = signal in step["before"]
        raised = signal in step["raised"]
        after = signal in step["sticky"]
        if raised:
            event = "raised again" if before else "set"
        elif before and not after:
            event = "cleared"
        else:
            continue
        events.append(dict(line=step["line"], source=step["source"], event=event,
                           before=before, raised=raised, sticky=after, trap=step["trap"]))
    return dict(signal=signal, events=events, final_sticky=signal in report["sticky"],
                status=report["status"])


def pretty(report):
    for s in report["steps"]:
        value = s["result"]
        outcome = value["text"] + "  q=" + str(value["quantum"] or "—") if value else ""
        if s["trap"]:
            outcome = f"TRAP {s['trap']} (destination unchanged)"
        print(f"{s['line']:3}  {s['source']:<32} {outcome}")
        print("     raised", ",".join(s["raised"]) or "—", " | sticky", ",".join(s["sticky"]) or "—")
    print("status", report["status"])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="cmd", required=True)
    run = commands.add_parser("run", help="run a decimal register program")
    run.add_argument("program", type=Path)
    run.add_argument("--context", type=Path)
    run.add_argument("--save", type=Path)
    run.add_argument("--json", action="store_true")
    comp = commands.add_parser("compare", help="compare effects in two initial contexts")
    comp.add_argument("program", type=Path)
    comp.add_argument("left", type=Path)
    comp.add_argument("right", type=Path)
    check = commands.add_parser("replay", help="verify a saved receipt in a fresh context")
    check.add_argument("receipt", type=Path)
    hist = commands.add_parser("signal", help="trace a signal through a verified receipt")
    hist.add_argument("receipt", type=Path)
    hist.add_argument("name", choices=sorted(SIGNALS))
    args = p.parse_args(argv)
    try:
        if args.cmd == "signal":
            print(json.dumps(signal_history(replay(args.receipt), args.name), indent=2))
            return 0
        if args.cmd == "replay":
            report = replay(args.receipt)
            print("Verified", len(report["steps"]), "instructions;", report["status"])
            return 0
        source = args.program.read_text(encoding="utf-8")
        if args.cmd == "compare":
            print(json.dumps(compare(source,read_json(args.left),read_json(args.right)),indent=2))
            return 0
        initial, _ = configuration(read_json(args.context) if args.context else {})
        report = execute(source, initial)
        if args.save:
            if any(args.save.resolve() == name.resolve() for name in (args.program, args.context) if name):
                raise ProgramError("output receipt must differ from the input program and context")
            save_receipt(args.save, {"format":FORMAT,"source":source,"initial":initial,"report":report})
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            pretty(report)
        return int(report["status"] == "trapped")
    except (ValueError, OSError, RecursionError) as exc:
        print(f"witness: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
