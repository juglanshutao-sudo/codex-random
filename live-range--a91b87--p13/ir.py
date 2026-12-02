"""Small non-SSA integer IR with explicit control-flow edges."""
from dataclasses import dataclass
import re

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
NUMBER = re.compile(r"-?[0-9]+")
OPS = {"const": 1, "arg": 1, "copy": 1, "add": 2, "sub": 2, "mul": 2, "lt": 2, "eq": 2}
TERMS = {"jmp": 1, "br": 3, "ret": 1}


@dataclass(frozen=True)
class Inst:
    line: int
    text: str
    dest: str | None
    op: str
    args: tuple[str, ...]

    @property
    def uses(self):
        if self.op in {"const", "arg", "jmp"}:
            return ()
        if self.op == "br":
            return self.args[:1]
        return self.args

    @property
    def targets(self):
        if self.op == "jmp":
            return self.args
        if self.op == "br":
            return self.args[1:]
        return ()


def parse(source):
    blocks = {}
    current = None
    for line, raw in enumerate(source.splitlines(), 1):
        text = raw.split("#", 1)[0].strip()
        if not text:
            continue

        def fail(message):
            raise ValueError(f"line {line}: {message}")

        if text.endswith(":"):
            label = text[:-1]
            if not NAME.fullmatch(label) or label in blocks:
                fail(f"invalid or repeated label {label!r}")
            current = blocks[label] = []
            continue
        if current is None:
            fail("expected a block label")
        if current and current[-1].op in TERMS:
            fail("instruction after terminator")
        words = text.replace("=", " = ").split()
        if len(words) >= 3 and words[1] == "=":
            dest, op, args = words[0], words[2], tuple(words[3:])
            if not NAME.fullmatch(dest) or OPS.get(op) != len(args):
                fail("invalid assignment or operand count")
        else:
            dest, op, args = None, words[0], tuple(words[1:])
            if TERMS.get(op) != len(args):
                fail("invalid terminator or operand count")
        if op in {"arg", "const"}:
            if not NUMBER.fullmatch(args[0]) or (op == "arg" and int(args[0]) < 0):
                fail(f"invalid integer for {op}")
        elif not all(NAME.fullmatch(arg) for arg in args):
            fail(f"expected variable or label in {op}")
        current.append(Inst(line, text, dest, op, args))
    if not blocks:
        raise ValueError("empty program")
    for name, instructions in blocks.items():
        if not instructions or instructions[-1].op not in TERMS:
            raise ValueError(f"block {name} needs jmp, br or ret")
        for target in instructions[-1].targets:
            if target not in blocks:
                raise ValueError(f"line {instructions[-1].line}: unknown target {target}")
    pending = [next(iter(blocks))]
    reached = set()
    while pending:
        name = pending.pop()
        if name not in reached:
            reached.add(name)
            pending.extend(blocks[name][-1].targets)
    if len(reached) != len(blocks):
        raise ValueError("unreachable blocks: " + ", ".join(sorted(blocks.keys() - reached)))
    return blocks
