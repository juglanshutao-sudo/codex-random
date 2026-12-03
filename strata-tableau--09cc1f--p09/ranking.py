"""Recursive constraint demotion and comparison-level explanations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    line: int
    name: str
    counts: tuple[int, ...]
    winner: bool


@dataclass(frozen=True)
class Comparison:
    group: str
    winner: Candidate
    rival: Candidate
    signs: str
    source: str


def rival_rows(group, winner, candidates, source):
    rows = []
    for rival in candidates:
        if rival != winner:
            signs = "".join("W" if w < r else "L" if w > r else "="
                            for w, r in zip(winner.counts, rival.counts))
            rows.append(Comparison(group, winner, rival, signs, source))
    return rows


def compare(groups):
    comparisons = []
    for group, candidates in groups.items():
        winner = next(candidate for candidate in candidates if candidate.winner)
        comparisons.extend(rival_rows(group, winner, candidates, "training"))
    return comparisons


def demote(width, rows):
    """Return layers, the comparisons each layer resolves, and any stuck rows."""
    remaining = list(range(width))
    pending = list(rows)
    stages = []
    while remaining:
        layer = tuple(col for col in remaining if all(row.signs[col] != "L" for row in pending))
        if not layer:
            break
        covered = []
        deferred = []
        for row in pending:
            (covered if any(row.signs[col] == "W" for col in layer) else deferred).append(row)
        stages.append((layer, covered))
        pending = deferred
        remaining = [col for col in remaining if col not in layer]
    return stages, pending


def minimal_core(width, pending):
    core = list(pending)
    index = 0
    while index < len(core):
        trial = core[:index] + core[index + 1:]
        if demote(width, trial)[1]:
            core = trial
        else:
            index += 1
    return core


def contradiction(width, pending):
    core = minimal_core(width, pending)
    repairs = []
    for index in range(len(core)):
        stages, stuck = demote(width, core[:index] + core[index + 1:])
        assert not stuck
        repairs.append([col for layer, _ in stages for col in layer])
    return core, repairs
