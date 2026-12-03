"""Assembly and structural decoding for the UL1 teaching instruction format."""
import re

IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
ARGS = {
    "slot": "s", "scope": "s", "end": "s", "open": "s", "close": "s",
    "move": "ss", "read": "s", "call": "ss", "throw": "s", "jump": "p",
    "branch": "p", "push": "i", "coin": "", "nonzero": "", "drop": "", "ret": "",
}


class FormatError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise FormatError(message)


def ident(s):
    return isinstance(s, str) and bool(IDENT.fullmatch(s))


def assemble(source):
    code, lines, labels, guards, signatures, throws = [], [], {}, [], {}, []
    def label(s):
        require(s in labels, f"unknown label {s}")
        return labels[s]
    for line, raw in enumerate(source.splitlines(), 1):
        fields = raw.split(";", 1)[0].split()
        if not fields:
            continue
        op, *args = fields
        if op.endswith(":"):
            name = op[:-1]
            require(ident(name) and not args and name not in labels, f"line {line}: invalid/duplicate label")
            labels[name] = len(code)
        elif op == ".catch":
            require(len(args) == 4, f"line {line}: expected .catch start end exception target")
            guards.append(args)
        elif op == ".throws":
            throws.extend(args)
        elif op == ".extern":
            require(len(args) >= 2 and args[0] not in signatures, f"line {line}: invalid/duplicate signature")
            signatures[args[0]] = args[1:]
        else:
            require(op in ARGS and len(args) == len(ARGS[op]), f"line {line}: unknown opcode or wrong arity: {op}")
            code.append(fields)
            lines.append(line)
    for pc, ins in enumerate(code):
        if ins[0] in ("jump", "branch"):
            ins[1] = label(ins[1])
        if ins[0] == "push":
            try:
                ins[1] = int(ins[1], 10)
            except ValueError as e:
                raise FormatError(f"line {lines[pc]}: expected decimal integer") from e
    obj = dict(format="UL1", code=code, lines=lines, throws=throws, externs=signatures,
               catches=[[label(a), label(b), kind, label(t)] for a, b, kind, t in guards])
    return Program(obj)


class Program:
    def __init__(self, obj):
        require(isinstance(obj, dict) and obj.get("format") == "UL1", "expected UL1 object")
        self.obj = obj
        self.code, self.lines = obj.get("code"), obj.get("lines")
        self.throws, self.externs, self.catches = (obj.get(k) for k in ("throws", "externs", "catches"))
        require(isinstance(self.code, list) and self.code, "empty instruction stream")
        n = len(self.code)
        require(isinstance(self.lines, list) and len(self.lines) == n and
                all(type(x) is int and x > 0 for x in self.lines), "invalid source map")
        require(isinstance(self.throws, list) and all(ident(x) for x in self.throws), "invalid throws list")
        require(isinstance(self.externs, dict), "invalid extern table")
        for name, sig in self.externs.items():
            require(ident(name) and name not in ARGS and isinstance(sig, list) and sig and
                    sig[0] in ("borrow", "consume") and all(ident(x) for x in sig[1:])
                    and len(sig[1:]) == len(set(sig[1:])), "invalid extern signature")
        self.scopes, self.slots = [], {}
        inside, scope_names = (), set()
        for pc, ins in enumerate(self.code):
            at = f"pc {pc} (line {self.lines[pc]})"
            require(isinstance(ins, list) and ins and isinstance(ins[0], str)
                    and ins[0] in ARGS, f"{at}: invalid opcode")
            op, *args = ins
            require(len(args) == len(ARGS[op]), f"{at}: wrong arity")
            for tag, value in zip(ARGS[op], args):
                require(ident(value) if tag == "s" else type(value) is int, f"{at}: invalid operand")
                if tag == "p":
                    require(0 <= value < n, f"{at}: target outside code")
            self.scopes.append(inside)
            if op == "scope":
                require(args[0] not in scope_names, f"{at}: repeated scope")
                scope_names.add(args[0])
                inside += (args[0],)
            if op == "end":
                require(inside and inside[-1] == args[0], f"{at}: mismatched end")
                inside = inside[:-1]
            if op == "slot":
                require(args[0] not in self.slots, f"{at}: repeated slot")
                self.slots[args[0]] = inside
            if op == "call":
                require(args[0] in self.externs, f"{at}: unknown extern {args[0]}")
            uses = args if op in ("read", "open", "close", "move") else args[1:] if op == "call" else ()
            for s in uses:
                require(s in self.slots and inside[:len(self.slots[s])] == self.slots[s],
                        f"{at}: slot {s} outside declaration")
        require(not inside, "unterminated scope")
        require(isinstance(self.catches, list), "invalid catch table")
        ordered = []
        for g in self.catches:
            require(isinstance(g, list) and len(g) == 4, "invalid catch entry")
            a, b, k, t = g
            require(all(type(v) is int for v in (a,b,t)) and 0 <= a < b <= n and
                    0 <= t < n and ident(k), "invalid catch bounds, type or target")
            for c, d, j, _ in ordered:
                require(not (a < c < b < d or c < a < d < b), "crossing protected ranges")
                require((a,b,k) != (c,d,j), "duplicate catch")
            ordered.append(g)
        self.handlers = sorted(ordered, key=lambda g: g[1] - g[0])

    def handler(self, pc, kind):
        return next((t for a, b, k, t in self.handlers if a <= pc < b and k == kind), None)

    def visible(self, slot, pc):
        home = self.slots[slot]
        return self.scopes[pc][:len(home)] == home
