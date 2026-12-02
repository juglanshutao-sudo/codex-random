"""Execute a checkpoint schedule on a deterministic nonlinear scalar chain."""
from dataclasses import asdict, dataclass
from math import cos, sin
from typing import Iterable

Action = tuple[str, int]
INITIAL = 0.37


def step(x: float, index: int, weight: int, differentiate: bool = False):
    """Take 'weight' microsteps. The local tangent requires constant scratch."""
    tangent = 1.0
    for micro in range(weight):
        phase = x + 0.37 * index + 0.11 * micro
        if differentiate:
            tangent *= 1.0 + 0.007 * cos(phase)
        x += 0.007 * sin(phase)
    return x, tangent


def reference(weights: list[int], initial: float = INITIAL):
    tape = [initial]
    for i, weight in enumerate(weights):
        tape.append(step(tape[-1], i, weight)[0])
    gradient = tape[-1]
    for i in reversed(range(len(weights))):
        gradient *= step(tape[i], i, weights[i], True)[1]
    return tape[-1] ** 2 / 2, gradient


@dataclass
class Run:
    replay: int
    forward: int
    primal: int
    peak: int
    saves: int
    loads: int
    loss: float
    gradient: float

    def fields(self):
        return asdict(self)


def execute(weights: list[int], slots: int, actions: Iterable[Action]) -> Run:
    checkpoints = {}
    position = 0
    state = INITIAL
    expected = len(weights)
    forward = peak = saves = loads = 0
    gradient = loss = 0.0
    for operation, index in actions:
        if not 0 <= index <= len(weights):
            raise ValueError("state index outside chain")
        if operation == "advance":
            if position > index:
                raise ValueError("advance must move forward")
            for i in range(position, index):
                state = step(state, i, weights[i])[0]
                forward += weights[i]
            position = index
        elif operation == "save":
            if index != position or index in checkpoints or index == 0 or len(checkpoints) >= slots:
                raise ValueError("invalid save or slot overflow")
            checkpoints[index] = state
            saves += 1
            peak = max(peak, len(checkpoints))
        elif operation == "restore":
            if index != 0 and index not in checkpoints:
                raise ValueError("snapshot unavailable")
            state = INITIAL if index == 0 else checkpoints[index]
            position = index
            loads += index != 0
        elif operation == "drop":
            if index not in checkpoints:
                raise ValueError("cannot drop absent snapshot")
            del checkpoints[index]
        elif operation == "visit":
            if position != index or index != expected:
                raise ValueError("terminal and reverse states must be visited in order")
            if index == len(weights):
                loss = state ** 2 / 2
                gradient = state
            else:
                gradient *= step(state, index, weights[index], True)[1]
            expected -= 1
        else:
            raise ValueError(f"unknown action {operation}")
    if expected != -1 or checkpoints:
        raise ValueError("unfinished schedule")
    primal = sum(weights)
    return Run(forward - primal, forward, primal, peak, saves, loads, loss, gradient)


def static_actions(n: int, cuts: tuple[int, ...]) -> Iterable[Action]:
    for cut in cuts:
        yield "advance", cut
        yield "save", cut
    yield "advance", n
    yield "visit", n
    bases = [0, *cuts]
    for target in reversed(range(n)):
        base = bases[-1]
        yield "restore", base
        if base != target:
            yield "advance", target
        yield "visit", target
        if target == base and target:
            yield "drop", target
            bases.pop()


def periodic(n: int, slots: int) -> tuple[int, ...]:
    groups = min(slots + 1, n)
    return tuple(j * n // groups for j in range(1, groups))
