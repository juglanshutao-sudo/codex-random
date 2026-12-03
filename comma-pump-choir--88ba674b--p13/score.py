"""Exact tuning constraints. Graph vertices are note *events*, plus a fixed 1 Hz reference."""
from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import combinations
from math import log2
import re

VOICES = ('B', 'T', 'A', 'S')
HZ = '@1Hz'


class ScoreError(ValueError):
    pass


def positive(word):
    if not re.fullmatch(r'(?:\d{1,9}(?:/\d{1,9}|\.\d{1,9})?)', word):
        raise ScoreError(f'expected a positive integer, decimal or fraction, got {word!r}')
    try:
        value = Q(word)
    except (ValueError, ZeroDivisionError):
        raise ScoreError(f'invalid ratio {word!r}') from None
    if value <= 0:
        raise ScoreError('ratio, tempo, duration and frequency must be positive')
    return value


@dataclass(frozen=True)
class Chord:
    name: str
    start: Q
    beats: Q
    pitch: dict
    ratios: dict
    line: int


@dataclass(frozen=True)
class Step:
    a: str
    b: str
    ratio: Q
    line: int
    kind: str
    reverse: bool = False

    def inverse(self):
        return Step(self.b, self.a, 1 / self.ratio, self.line, self.kind, not self.reverse)


class Conflict(ScoreError):
    def __init__(self, cycle, chords):
        self.cycle = cycle
        self.chords = chords
        super().__init__(f'line {cycle[-1].line}: inconsistent constraint')


def path(graph, a, b):
    """Fewest edges, then lexicographically smallest sequence of source lines."""
    # Explore backwards so every shortest continuation moves one layer toward b.
    layers = [[b]]
    distance = {b: 0}
    while a not in distance:
        deeper = []
        depth = len(layers)
        for node in layers[-1]:
            for edge in graph[node]:
                if edge.b not in distance:
                    distance[edge.b] = depth
                    deeper.append(edge.b)
        if not deeper:
            return None
        layers.append(deeper)

    # Equal first-line choices can diverge on the *next* source line. Rank the
    # entire remaining line sequence, without storing every route or enumerating paths.
    rank = {b: 0}
    best = {}
    for depth, layer in enumerate(layers[1:], 1):
        keys = {}
        for node in layer:
            choices = (e for e in graph[node] if distance.get(e.b) == depth-1)
            step = min(choices, key=lambda e: (e.line, rank[e.b]))
            best[node] = step
            keys[node] = (step.line, rank[step.b])
        ordered = {key: i for i, key in enumerate(sorted(set(keys.values())))}
        rank.update((node, ordered[key]) for node, key in keys.items())
    result = []
    while a != b:
        step = best[a]
        result.append(step)
        a = step.b
    return result


def product(steps):
    value = Q(1)
    for step in steps:
        value *= step.ratio
    return value


def insert(graph, step, chords):
    old = path(graph, step.a, step.b)
    if old is not None and product(old) != step.ratio:
        raise Conflict(old + [step.inverse()], chords)
    graph[step.a].append(step)
    graph[step.b].append(step.inverse())


@dataclass
class Score:
    chords: dict
    hz: dict
    holds: set
    tempo: Q


def compile_score(source):
    graph = defaultdict(list)
    chords = {}
    holds = set()
    tempo = Q(96)
    seen_tempo = False
    cursor = Q(0)
    notes = {}
    for line, raw in enumerate(source.splitlines(), 1):
        words = re.split(r'(?<!\S)#', raw, maxsplit=1)[0].split()
        if not words or words[0].startswith('#'):
            continue
        op, *args = words
        try:
            if op == 'tempo' and len(args) == 1:
                if chords or seen_tempo:
                    raise ScoreError('tempo may appear once before the first chord')
                tempo = positive(args[0])
                seen_tempo = True
            elif op == 'chord' and len(args) == 6:
                name, duration, *entries = args
                if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}', name) or name in chords:
                    raise ScoreError('chord IDs must be unique ASCII identifiers')
                beats = positive(duration)
                pitch, ratios = {}, {}
                for entry in entries:
                    match = re.fullmatch(r'([BTAS])=([A-G](?:#|b)?-?[0-9])@(.+)', entry)
                    if not match:
                        raise ScoreError(f'expected VOICE=NOTEoctave@ratio, got {entry!r}')
                    voice, label, ratio = match.groups()
                    pitch[voice], ratios[voice] = label, positive(ratio)
                if set(pitch) != set(VOICES):
                    raise ScoreError('expected four distinct voices B T A S')
                chord = Chord(name, cursor, beats, pitch, ratios, line)
                chords[name] = chord
                for voice in VOICES:
                    notes[f'{name}.{voice}'] = (chord, voice)
                cursor += beats
                for a, b in combinations(VOICES, 2):
                    insert(graph, Step(f'{name}.{a}', f'{name}.{b}', ratios[b]/ratios[a], line, op), chords)
            elif (op in ('anchor', 'hold') and len(args) == 2) or (op == 'close' and len(args) in (2, 3)):
                a, b = args[:2]
                for key in ([a] if op == 'anchor' else [a, b]):
                    if key not in notes:
                        raise ScoreError(f'unknown note {key!r}; declare its chord first')
                if op == 'anchor':
                    step = Step(HZ, a, positive(b), line, op)
                else:
                    if op == 'hold':
                        x, vx = notes[a]
                        y, vy = notes[b]
                        if vx != vy or x.pitch[vx] != y.pitch[vy] or x.start+x.beats != y.start:
                            raise ScoreError('hold requires consecutive chords, same voice, note spelling and octave')
                        holds.add((a, b))
                    step = Step(a, b, positive(args[2]) if len(args) == 3 else Q(1), line, op)
                insert(graph, step, chords)
            else:
                raise ScoreError(f'invalid {op!r} command or argument count')
        except Conflict:
            raise
        except ScoreError as exc:
            raise ScoreError(f'line {line}: {exc}') from None
    if not chords:
        raise ScoreError('score contains no chords')
    hz = {HZ: Q(1)}
    queue = deque([HZ])
    while queue:
        a = queue.popleft()
        for edge in graph[a]:
            if edge.b not in hz:
                hz[edge.b] = hz[a] * edge.ratio
                queue.append(edge.b)
    for key, (chord, _) in notes.items():
        if key not in hz:
            raise ScoreError(f'line {chord.line}: {key} has no frequency anchor in its component')
    return Score(chords, hz, holds, tempo)


def describe(conflict):
    lines = [str(conflict), f'shortest inconsistent cycle in first failing prefix: {len(conflict.cycle)} edges']
    def label(key):
        if key == HZ:
            return '1 Hz'
        name, voice = key.split('.')
        chord = conflict.chords[name]
        return f'{key}({chord.pitch[voice]}, beat {chord.start+1})'
    cum = Q(1)
    for edge in conflict.cycle:
        cum *= edge.ratio
        direction = 'reverse' if edge.reverse else 'forward'
        lines.append(f'L{edge.line:<3} {edge.kind:<6} {direction:<7} {label(edge.a)} -> {label(edge.b)}'
                     f'   × {edge.ratio}   = {cum}')
    lines.append(f'cycle product {cum} ({1200 * (log2(cum.numerator)-log2(cum.denominator)):+.6f} cents)')
    return '\n'.join(lines)
