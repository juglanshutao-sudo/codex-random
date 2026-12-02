"""Line-oriented interpreter for the two-bed, five-opcode knitout subset."""
import argparse
import json
import re
import sys
from decimal import Decimal
from pathlib import Path


class Invalid(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def needle(token):
    match = re.fullmatch(r"([fb])(-?[0-9]{1,64})", token)
    if not match:
        raise Invalid("needle", f"expected f or b with an integer index (1–64 digits), got {token!r}")
    return f"{match[1]}{int(match[2])}"


def rack_value(token):
    if len(token) > 128 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", token):
        raise Invalid("rack", f"expected finite decimal offset (up to 128 characters), got {token!r}")
    return Decimal(token)


class Ledger:
    def __init__(self):
        self.rack = Decimal(0)
        self.beds = {}
        self.loops = {}
        self.events = []
        self.messages = []
        self.error = None
        self.carriers = None

    def notice(self, line, code, message):
        self.messages.append(dict(line=line, code=code, message=message))

    def step(self, fields, line):
        op, *args = fields
        event = dict(line=line, op=op)
        if op == "rack":
            if len(args) != 1:
                raise Invalid("arity", "rack requires one offset")
            self.rack = rack_value(args[0])
            event["rack"] = str(self.rack)
        elif op in ("knit", "tuck"):
            if len(args) < 2:
                raise Invalid("arity", f"{op} requires direction and needle")
            direction, raw, *carriers = args
            if direction not in ("+", "-"):
                raise Invalid("direction", "direction must be + or -")
            n = needle(raw)
            if any("," in c for c in carriers) or len(set(carriers)) != len(carriers):
                raise Invalid("carrier", "expected a set of distinct carrier names")
            if self.carriers is not None and not set(carriers) <= self.carriers:
                raise Invalid("carrier", "operation uses an undeclared carrier")
            event.update(needle=n, direction=direction, carriers=carriers)
            if carriers:
                ident = len(self.loops) + 1
                parents = list(self.beds.get(n, [])) if op == "knit" else []
                self.loops[ident] = dict(id=ident, line=line, needle=n, direction=direction,
                                         carriers=carriers, parents=parents, moves=[], end=None)
                event["created"] = ident
                if op == "knit":
                    for p in parents:
                        self.loops[p]["end"] = dict(line=line, reason="knit", child=ident)
                    self.beds[n] = [ident]
                    if not parents:
                        self.notice(line, "knit-on-empty", f"loop {ident} has no previous loop on {n}")
                else:
                    self.beds.setdefault(n, []).append(ident)
            elif op == "knit":
                self.drop(n, line, event)
        elif op == "drop":
            if len(args) != 1:
                raise Invalid("arity", "drop requires one needle")
            n = needle(args[0])
            event["needle"] = n
            self.drop(n, line, event)
        elif op == "xfer":
            if len(args) != 2:
                raise Invalid("arity", "xfer requires source and destination")
            src, dst = map(needle, args)
            if src[0] == dst[0]:
                raise Invalid("same-bed", "transfer requires opposite beds")
            f, b = (src, dst) if src[0] == "f" else (dst, src)
            required = int(f[1:]) - int(b[1:])
            if required != self.rack:
                raise Invalid("alignment", f"{src} → {dst} requires rack {required}, current rack {self.rack}")
            moved = self.beds.pop(src, [])
            if moved:
                self.beds.setdefault(dst, []).extend(moved)
                for ident in moved:
                    self.loops[ident]["moves"].append(dict(line=line, src=src, dst=dst))
            else:
                self.notice(line, "empty-transfer", f"{src} holds no loops")
            event.update(src=src, dst=dst, moved=moved)
        else:
            raise Invalid("unsupported", f"unsupported opcode {op!r}")
        self.events.append(event)

    def drop(self, n, line, event):
        dropped = self.beds.pop(n, [])
        event["dropped"] = dropped
        for ident in dropped:
            self.loops[ident]["end"] = dict(line=line, reason="drop")
        self.notice(line, "drop" if dropped else "empty-drop", f"{n} released {len(dropped)} loop(s)")

    def report(self, focus=None):
        result = dict(schema=1, ok=self.error is None, error=self.error, messages=self.messages,
                      state=dict(rack=str(self.rack), needles=self.beds))
        if focus is None:
            result.update(events=self.events, loops=list(self.loops.values()))
        else:
            held = self.beds.get(focus, [])
            pending = list(held)
            seen = set()
            while pending:
                ident = pending.pop()
                if ident not in seen:
                    seen.add(ident)
                    pending.extend(self.loops[ident]["parents"])
            result["focus"] = dict(needle=focus, held=held, ancestry=[self.loops[i] for i in sorted(seen)])
        return result


def interpret(lines, stop):
    ledger = Ledger()
    header = True
    warned = False
    for line, raw in enumerate(lines[:stop], 1):
        try:
            if line == 1:
                match = re.fullmatch(r";!knitout-([0-9]+)", raw)
                if not match:
                    raise Invalid("magic", "line 1 must be ;!knitout-VERSION")
                version = match[1].lstrip("0") or "0"
                if len(version) > 1 or version > "2":
                    ledger.notice(line, "version", "file declares a version newer than 2")
                continue
            if header and raw.startswith(";;Carriers:"):
                if ledger.carriers is not None:
                    raise Invalid("carrier-header", "duplicate Carriers header")
                layout = raw.partition(":")[2].strip()
                names = re.split(r"[\s,;]+", layout)
                if not layout or "" in names or len(names) != len(set(names)):
                    raise Invalid("carrier-header", "empty or repeated carrier in layout")
                ledger.carriers = set(names)
                continue
            code = raw.partition(";")[0].split()
            if not code:
                continue
            header = False
            if ledger.carriers is None and not warned:
                ledger.notice(line, "missing-carriers", "Carriers header absent, carrier names are unchecked")
                warned = True
            ledger.step(code, line)
        except Invalid as e:
            ledger.error = dict(line=line, source=raw, code=e.code, message=str(e))
            break
    if not lines:
        ledger.error = dict(line=1, source="", code="magic", message="empty input, expected ;!knitout-VERSION")
    elif stop and header and ledger.carriers is None and ledger.error is None:
        ledger.notice(1, "missing-carriers", "no Carriers header in the inspected prefix")
    return ledger


def main(argv=None):
    parser = argparse.ArgumentParser(description="Trace two-bed knitout loops. Output is UTF-8 JSON.")
    parser.add_argument("file", help="UTF-8 knitout file or - for stdin")
    parser.add_argument("--at", type=int, metavar="LINE", help="execute through this physical line (0 = before file)")
    parser.add_argument("--needle", type=needle, help="inspect held loops and their entire ancestry, e.g. b1")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        lines = raw.decode("utf-8").splitlines()
    except (OSError, UnicodeError) as e:
        parser.exit(2, f"loopledger: {e}\n")
    stop = len(lines) if args.at is None else args.at
    if stop < 0 or stop > len(lines):
        parser.error(f"--at must be within 0..{len(lines)}")
    ledger = interpret(lines, stop)
    result = ledger.report(args.needle)
    result["through"] = ledger.error["line"] - 1 if ledger.error else stop
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ledger.error is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
