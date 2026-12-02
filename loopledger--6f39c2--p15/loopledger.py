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


def physical_lines(text):
    """Split LF or CRLF only. Other Unicode characters belong to their line."""
    if not text:
        return []
    parts = text.replace("\r\n", "\n").split("\n")
    if parts[-1] == "":
        parts.pop()
    return parts


def carrier_names(layout):
    names = set()
    for rail in layout.split():
        sides = rail.split(";")
        if len(sides) > 2 or not any(sides):
            raise Invalid("carrier-header", f"invalid rail layout {rail!r}")
        for side in filter(None, sides):
            for name in side.split(","):
                if not name or name in names:
                    raise Invalid("carrier-header", "empty or repeated carrier in layout")
                names.add(name)
    if not names:
        raise Invalid("carrier-header", "empty carrier layout")
    return names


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

    def ancestors(self, roots):
        pending = list(roots)
        seen = set()
        while pending:
            ident = pending.pop()
            if ident not in seen:
                seen.add(ident)
                pending.extend(self.loops[ident]["parents"])
        return sorted(seen)

    def explain(self, ident, lines):
        """Trace all inputs to one loop and follow its structural successors."""
        result = dict(schema=1, ok=self.error is None, error=self.error)
        if self.error:
            result["state"] = dict(rack=str(self.rack), needles=self.beds)
        if ident not in self.loops:
            result.update(ok=False, trace=dict(id=ident, found=False),
                          query_error="loop ID was not created in the executed prefix")
            return result

        inputs = self.ancestors(self.loops[ident]["parents"])
        chain = [ident]
        current = self.loops[ident]
        while current["end"] and current["end"]["reason"] == "knit":
            chain.append(current["end"]["child"])
            current = self.loops[chain[-1]]
        last_needle = current["moves"][-1]["dst"] if current["moves"] else current["needle"]
        terminal = dict(id=current["id"], needle=last_needle,
                        status="dropped" if current["end"] else "held")

        records = [self.loops[i] for i in inputs + chain]
        relevant = set()
        transfers = set()
        for loop in records:
            relevant.add(loop["line"])
            transfers.update(move["line"] for move in loop["moves"])
            if loop["end"]:
                relevant.add(loop["end"]["line"])
        relevant.update(transfers)
        rack_line = None
        rack = "0"
        alignments = {}
        for event in self.events:
            if event["op"] == "rack":
                rack_line, rack = event["line"], event["rack"]
            elif event["line"] in transfers:
                alignments[event["line"]] = dict(rack=rack, rack_line=rack_line)
                if rack_line is not None:
                    relevant.add(rack_line)
        sources = []
        for line in sorted(relevant):
            raw = lines[line-1]
            entry = dict(line=line, text=raw)
            if line in alignments:
                entry["alignment"] = alignments[line]
            comment = raw.partition(";")[2]
            if comment.startswith("!source: "):
                entry["source_location"] = comment[len("!source: "):]
            sources.append(entry)
        result["trace"] = dict(id=ident, found=True, ancestors=inputs, successor_chain=chain,
                               terminal=terminal, loops=records, sources=sources)
        result["messages"] = [m for m in self.messages if m["line"] in relevant]
        return result

    def report(self, focus=None):
        result = dict(schema=1, ok=self.error is None, error=self.error, messages=self.messages,
                      state=dict(rack=str(self.rack), needles=self.beds))
        if focus is None:
            result.update(events=self.events, loops=list(self.loops.values()))
        else:
            held = self.beds.get(focus, [])
            result["focus"] = dict(needle=focus, held=held,
                                   ancestry=[self.loops[i] for i in self.ancestors(held)])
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
                ledger.carriers = carrier_names(layout)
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
    query = parser.add_mutually_exclusive_group()
    query.add_argument("--loop", type=int, metavar="ID", help="trace one loop through all later stitches")
    query.add_argument("--needle", type=needle, help="inspect held loops and their entire ancestry, e.g. b1")
    args = parser.parse_args(argv)
    if args.loop is not None and args.loop < 1:
        parser.error("--loop requires a positive ID")
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        lines = physical_lines(raw.decode("utf-8"))
    except (OSError, UnicodeError) as e:
        parser.exit(2, f"loopledger: {e}\n")
    stop = len(lines) if args.at is None else args.at
    if stop < 0 or stop > len(lines):
        parser.error(f"--at must be within 0..{len(lines)}")
    ledger = interpret(lines, stop)
    result = ledger.explain(args.loop, lines) if args.loop is not None else ledger.report(args.needle)
    result["through"] = ledger.error["line"] - 1 if ledger.error else stop
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
