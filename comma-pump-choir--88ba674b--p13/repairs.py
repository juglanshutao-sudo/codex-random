"""Test single-hold edits against the entire source and trace verified rehearsal choices."""
from dataclasses import dataclass
from math import log2

from score import compile_score, ScoreError, Conflict, Score, Step


def release(source, line):
    lines = source.splitlines(keepends=True)
    index = line - 1
    if not 0 <= index < len(lines) or lines[index].split()[:1] != ['hold']:
        raise ScoreError(f'line {line} is not an active hold')
    lines[index] = '# released: ' + lines[index]
    return ''.join(lines)


@dataclass
class Attempt:
    hold: Step
    score: Score | None
    error: str = ''

    @property
    def jump(self):
        return self.score.hz[self.hold.b] / self.score.hz[self.hold.a]


def options(source, conflict):
    # Any single deletion that repairs this score must touch the witnessed cycle.
    # Checking every hold on that cycle is thus exhaustive for one-line hold edits.
    attempts = []
    for edge in sorted(conflict.cycle, key=lambda e: e.line):
        if edge.kind != 'hold':
            continue
        hold = edge.inverse() if edge.reverse else edge
        try:
            valid = compile_score(release(source, hold.line))
        except ScoreError as error:
            reason = str(error)
            if isinstance(error, Conflict):
                reason += ' (cycle lines ' + ','.join(str(e.line) for e in error.cycle) + ')'
            attempts.append(Attempt(hold, None, reason))
        else:
            attempts.append(Attempt(hold, valid))
    return attempts


def cents(value):
    return 1200 * (log2(value.numerator) - log2(value.denominator))


def guidance(attempts):
    lines = ['Single-hold candidates from this witness, each recompiled through the entire score:']
    for attempt in attempts:
        edge, sc = attempt.hold, attempt.score
        label = f'L{edge.line} hold {edge.a} -> {edge.b}'
        if sc is None:
            lines.append(f'  {label}: rejected; {attempt.error}')
            continue
        chord_name, voice = edge.b.split('.')
        chord = sc.chords[chord_name]
        lines.append(f'  {label}: verified; {voice} {chord.pitch[voice]}, beat {chord.start+1}; '
                     f'{sc.hz[edge.a]} -> {sc.hz[edge.b]} Hz, × {attempt.jump} ({cents(attempt.jump):+.6f} cents)')
    if not any(r.score is not None for r in attempts):
        lines.append('No single hold release makes the whole score compile.')
    return '\n'.join(lines)
