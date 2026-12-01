"""Partial deterministic machines consuming one Unicode scalar per arc."""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Arc:
    target: str
    output: str


@dataclass
class Machine:
    name: str
    start: str
    arcs: dict[str, dict[str, Arc]]
    finals: dict[str, str]


@dataclass
class Result:
    # None means rejection. An accepted empty output is the empty string.
    output: str | None
    state: str
    consumed: int
    reason: str | None
    trace: list[dict]


def run(machine: Machine, word: str, trace: bool = False) -> Result:
    state = machine.start
    pieces, events = [], []
    for index, char in enumerate(word):
        arc = machine.arcs[state].get(char)
        if arc is None:
            if trace:
                events.append(dict(kind="missing", index=index, state=state, input=char))
            return Result(None, state, index, "missing-transition", events)
        if trace:
            events.append(dict(kind="step", index=index, state=state, input=char,
                               emit=arc.output, target=arc.target))
        pieces.append(arc.output)
        state = arc.target
    if state not in machine.finals:
        if trace:
            events.append(dict(kind="nonfinal", index=len(word), state=state))
        return Result(None, state, len(word), "nonfinal-at-eof", events)
    tail = machine.finals[state]
    if trace:
        events.append(dict(kind="final", index=len(word), state=state, emit=tail))
    pieces.append(tail)
    return Result("".join(pieces), state, len(word), None, events)


def feed(machine: Machine, state: str, chunk: str) -> tuple[str, str] | None:
    """Advance without asking whether the downstream input has ended."""
    pieces = []
    for char in chunk:
        arc = machine.arcs[state].get(char)
        if arc is None:
            return None
        pieces.append(arc.output)
        state = arc.target
    return state, "".join(pieces)


def compose(left: Machine, right: Machine) -> tuple[Machine, dict[str, tuple[str, str]]]:
    initial = (left.start, right.start)
    names = {initial: "p0"}
    queue = deque([initial])
    rows, finals = {}, {}
    while queue:
        a, b = queue.popleft()
        current = names[a, b]
        row = rows[current] = {}
        if a in left.finals:
            finish = feed(right, b, left.finals[a])
            if finish is not None and finish[0] in right.finals:
                final_state, suffix = finish
                finals[current] = suffix + right.finals[final_state]
        for char, step in sorted(left.arcs[a].items()):
            advanced = feed(right, b, step.output)
            if advanced is None:
                continue
            target, output = advanced
            pair = (step.target, target)
            if pair not in names:
                names[pair] = f"p{len(names)}"
                queue.append(pair)
            row[char] = Arc(names[pair], output)
    product = Machine(f"{left.name}_then_{right.name}", "p0", rows, finals)
    return product, {name: pair for pair, name in names.items()}
