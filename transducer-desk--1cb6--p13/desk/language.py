"""Line-oriented source language and its deterministic serializer."""
from dataclasses import dataclass
import json
from pathlib import Path
import re

from .core import Arc, Machine


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int


class SourceError(ValueError):
    pass


IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
FORMS = {
    "machine": ("name",),
    "state": ("name",),
    "start": ("name",),
    "final": ("name", "string"),
    "arc": ("name", "string", "->", "name", "string"),
}


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def parse(text: str, path: str = "<input>") -> Machine:
    lines = text.split("\n")

    def fail(line, col, message):
        source = lines[line - 1].rstrip("\r")
        # A tab counts as one source column but uses its visual tab stop here.
        prefix = source[:col - 1]
        import unicodedata
        width = 0
        for char in prefix.expandtabs(4):
            if not unicodedata.combining(char):
                width += 2 if unicodedata.east_asian_width(char) in ("F", "W") else 1
        raise SourceError(f"{path}:{line}:{col}: {message}\n  {source.expandtabs(4)}\n  {' ' * width}^")

    def tokens(line, n):
        pos = 0
        while pos < len(line):
            char = line[pos]
            if char in " \t\r":
                pos += 1
                continue
            if char == "#":
                break
            start = pos
            if char == '"':
                try:
                    value, pos = json.JSONDecoder().raw_decode(line, pos)
                except json.JSONDecodeError as error:
                    fail(n, error.pos + 1, error.msg)
                if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
                    fail(n, start + 1, "unpaired Unicode surrogate")
                kind = "string"
            elif line.startswith("->", pos):
                kind, value, pos = "->", "->", pos + 2
            else:
                match = IDENT.match(line, pos)
                if not match:
                    fail(n, pos + 1, "expected identifier, quoted string or ->")
                value, pos = match.group(), match.end()
                kind = "name"
            yield Token(kind, value, n, start + 1)

    name, start_state = None, None
    states, arcs, finals, refs = {}, {}, {}, []
    for n, line in enumerate(lines, 1):
        items = list(tokens(line, n))
        if not items:
            continue
        command, *args = items
        form = FORMS.get(command.value) if command.kind == "name" else None
        if form is None:
            fail(n, command.col, "unknown directive (machine, state, start, final, arc)")
        for index, kind in enumerate(form):
            if index >= len(args):
                pos = args[-1].col if args else command.col
                # Use the lexer for comments; a quoted # is part of the value.
                last_start = pos - 1
                if line[last_start] == '"':
                    _, end = json.JSONDecoder().raw_decode(line, last_start)
                else:
                    end = last_start + len((args[-1] if args else command).value)
                fail(n, end + 1, f"expected {kind}")
            if args[index].kind != kind:
                fail(n, args[index].col, f"expected {kind}")
        if len(args) > len(form):
            fail(n, args[len(form)].col, "unexpected extra token")
        arg = args[0]
        if command.value == "machine":
            if name is not None:
                fail(n, arg.col, "duplicate machine declaration")
            name = arg.value
        elif command.value == "state":
            if arg.value in states:
                fail(n, arg.col, f"duplicate state {arg.value}")
            states[arg.value] = {}
        elif command.value == "start":
            if start_state is not None:
                fail(n, arg.col, "duplicate start declaration")
            start_state = arg.value
            refs.append(arg)
        elif command.value == "final":
            if arg.value in finals:
                fail(n, arg.col, f"duplicate final {arg.value}")
            finals[arg.value] = args[1].value
            refs.append(arg)
        else:
            source, label, _, target, output = args
            if len(label.value) != 1:
                fail(n, label.col, "input label must be exactly one Unicode scalar")
            key = (source.value, label.value)
            if key in arcs:
                fail(n, label.col, f"duplicate transition from {source.value} on {quote(label.value)}")
            arcs[key] = Arc(target.value, output.value)
            refs.extend((source, target))
    for ref in refs:
        if ref.value not in states:
            fail(ref.line, ref.col, f"undeclared state {ref.value}")
    for required, actual in (("machine", name), ("start", start_state)):
        if actual is None:
            fail(len(lines), len(lines[-1]) + 1, f"missing {required} declaration")
    for (source, char), arc in arcs.items():
        states[source][char] = arc
    return Machine(name, start_state, states, finals)


def load(path):
    return parse(Path(path).read_text(encoding="utf-8"), str(path))


def serialize(machine: Machine, pairs=None) -> str:
    lines = [f"machine {machine.name}", f"start {machine.start}"]
    for state in machine.arcs:
        annotation = f"  # {pairs[state][0]} × {pairs[state][1]}" if pairs else ""
        lines.append(f"state {state}{annotation}")
    for state, row in machine.arcs.items():
        if state in machine.finals:
            lines.append(f"final {state} {quote(machine.finals[state])}")
        for char, arc in sorted(row.items()):
            lines.append(f"arc {state} {quote(char)} -> {arc.target} {quote(arc.output)}")
    return "\n".join(lines) + "\n"
