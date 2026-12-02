#!/usr/bin/env python3
"""Arrange marked poem lines on a metrical grid and render a rehearsal track."""
import argparse
import array
from contextlib import ExitStack
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
import math
import os
import re
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
import wave

RATE = 16000
LEVELS = {'+': (1080, 19000), '-': (680, 8500)}
IDLE = {'S': 3, 'w': 2, '.': 0}
BREATH = {'S': 3, 'w': 1, '.': 0}


@dataclass(frozen=True)
class Line:
    source: int
    meter: str
    bpm: int
    tokens: tuple
    slots: tuple
    cost: int


def meter_value(value):
    if not 1 <= len(value) <= 256 or any(ch not in 'Sw.' for ch in value):
        raise ValueError('meter requires 1–256 slots made of S, w or .')
    return value


def tempo(value):
    try:
        number = int(value)
    except ValueError:
        number = 0
    if not 24 <= number <= 300:
        raise ValueError('bpm must be an integer from 24 to 300')
    return number


def mismatch(token, slot):
    return (token[0] == '+') != (slot == 'S')


def arrange(tokens, meter):
    """Global minima over prefixes, with one, two, or zero tokens in each slot."""
    n = len(tokens)
    if n > 2 * len(meter):
        raise ValueError('line exceeds meter capacity; lengthen the meter or split the line')
    # Suffix costs make the left-to-right preference (single, pair, empty) stable.
    tail = {n: 0}
    choices = []
    for slot in reversed(meter):
        costs = {}
        count_at = {}
        for i in range(n + 1):
            options = []
            if i < n:
                token = tokens[i]
                if token == '|':
                    options.append((1, BREATH[slot]))
                elif slot != '.':
                    penalty = 6 * mismatch(token, slot)
                    options.append((1, penalty))
                    if i + 1 < n and tokens[i+1] != '|':
                        options.append((2, penalty + 3 + 6 * (tokens[i+1][0] == '+')))
            options.append((0, IDLE[slot]))
            for count, cost in options:
                if i + count not in tail:
                    continue
                candidate = cost + tail[i + count]
                if i not in costs or candidate < costs[i]:
                    costs[i], count_at[i] = candidate, count
        choices.append(count_at)
        tail = costs
    if 0 not in tail:
        raise ValueError('line cannot fit pauses and syllables; lengthen the meter or split the line')
    position = 0
    aligned = []
    for counts in reversed(choices):
        take = counts[position]
        aligned.append(tokens[position:position + take])
        position += take
    return tuple(aligned), tail[0]


def parse(text, bpm_override=None, meter_override=None):
    if text.startswith('\ufeff'):
        text = text[1:]
    title, bpm, meter = 'Untitled rehearsal', 96, 'wSwSwSwS'
    lines = []
    for number, raw in enumerate(text.splitlines(), 1):
        raw = raw.strip()
        if not raw or raw.startswith('#'):
            continue
        try:
            if raw.startswith('@'):
                name, *parts = raw.split(maxsplit=1)
                if len(parts) != 1:
                    raise ValueError(f'{name} needs a value')
                value = parts[0]
                if name == '@title':
                    title = value
                elif name == '@bpm':
                    bpm = tempo(value)
                elif name == '@meter':
                    meter = meter_value(value)
                else:
                    raise ValueError(f'unknown directive {name}')
                continue
            tokens = tuple(raw.split())
            for token in tokens:
                if token != '|' and (len(token) < 2 or token[0] not in '+-'):
                    raise ValueError(f'{token!r} needs + or - before the syllable, or | for breath')
            grid = meter_override or meter
            slots, cost = arrange(tokens, grid)
            lines.append(Line(number, grid, bpm_override or bpm, tokens, slots, cost))
        except ValueError as exc:
            raise ValueError(f'line {number}: {exc}') from exc
    if not lines:
        raise ValueError('the source contains no marked lines')
    return title, lines


def select_lines(lines, span):
    if span is None:
        return 1, lines
    bounds = re.fullmatch(r'([1-9][0-9]*)(?:-([1-9][0-9]*))?', span)
    if not bounds:
        raise ValueError('--lines expects a poem line number or an inclusive range such as 2-4')
    first = int(bounds[1])
    last = int(bounds[2] or bounds[1])
    if not 1 <= first <= last <= len(lines):
        raise ValueError(f'--lines {span} is outside this {len(lines)}-line poem or reversed')
    return first, lines[first - 1:last]


def timing(lines, count_in=0):
    clock = Fraction(60 * count_in, lines[0].bpm)
    for line in lines:
        beat = Fraction(60, line.bpm)
        yield line, clock, beat
        clock += len(line.meter) * beat


def score_text(title, lines, first=1, count_in=0):
    output = [title, 'S strong slot   w weak slot   . rest slot   | breath',
              '+ stressed syllable   - light syllable   / second half of beat', '']
    if count_in:
        output.append(f'Count-in · {count_in} beats · {lines[0].bpm} BPM · first click accented')
        output.append('')
    for ordinal, (line, start, beat) in enumerate(timing(lines, count_in), first):
        output.append(f'Line {ordinal} · source {line.source} · {line.bpm} BPM · cost {line.cost}')
        for index, (slot, group) in enumerate(zip(line.meter, line.slots)):
            remark = ''
            if not group:
                label = '[rest]' if slot == '.' else '[space]'
            elif group[0] == '|':
                label = '[breath]'
            else:
                label = ' / '.join(group)
                if mismatch(group[0], slot):
                    remark = '  (stress differs from grid)'
                if len(group) == 2 and group[1][0] == '+':
                    remark += '  (offbeat stress)'
            output.append(f'  {float(start + index*beat):8.3f}s  {index+1:02} {slot}  {label}{remark}')
        output.append('')
    return '\n'.join(output) + '\n'


@lru_cache(maxsize=2)
def pulse(sign):
    freq, level = LEVELS[sign]
    values = array.array('h')
    length = round(0.040 * RATE)
    for n in range(length):
        phase = 2 * math.pi * freq * n / RATE
        # Short attack and taper keep both boundaries continuous.
        envelope = min(1, n / 15) * (1 - n / (length - 1)) ** 3
        values.append(round(level * envelope * math.sin(phase)))
    if sys.byteorder != 'little':
        values.byteswap()
    return values.tobytes()


def write_segment(out, onset, end, sign):
    count = 2 * (round(end * RATE) - round(onset * RATE))
    click = pulse(sign) if sign else b''
    out.writeframesraw(click[:count] + bytes(max(0, count - len(click))))


def write_track(path, lines, count_in=0):
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        lead_beat = Fraction(60, lines[0].bpm)
        for index in range(count_in):
            write_segment(out, index * lead_beat, (index + 1) * lead_beat, '+' if index == 0 else '-')
        for line, start, beat in timing(lines, count_in):
            for i, group in enumerate(line.slots):
                onset = start + i * beat
                parts = len(group) or 1
                for part in range(parts):
                    first = onset + beat * part / parts
                    last = onset + beat * (part + 1) / parts
                    sign = group[part][0] if group and group[0] != '|' else None
                    write_segment(out, first, last, sign)


def unique_paths(paths):
    for i, left in enumerate(paths):
        for right in paths[i+1:]:
            if left.resolve() == right.resolve() or (
                    left.exists() and right.exists() and left.samefile(right)):
                raise ValueError('input, score and WAV must use distinct paths')


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', help='UTF-8 marked poem, or - for standard input')
    cli.add_argument('--wav', type=Path, help='save mono 16-bit PCM practice clicks')
    cli.add_argument('--score', type=Path, help='save annotated score (default: print it)')
    cli.add_argument('--bpm', metavar='N', help='override all local tempos (24–300)')
    cli.add_argument('--meter', metavar='Sw.', help='override all local metrical templates')
    cli.add_argument('--lines', metavar='N[-M]', help='rehearse poem lines N through M, inclusive')
    cli.add_argument('--count-in', type=int, default=0, metavar='N',
                     help='lead with 0–32 click beats at the first rehearsed tempo')
    args = cli.parse_args(argv)
    try:
        paths = [p for p in (args.score, args.wav) if p]
        if args.source != '-':
            paths.append(Path(args.source))
        unique_paths(paths)
        text = sys.stdin.buffer.read().decode('utf-8') if args.source == '-' else Path(args.source).read_text(encoding='utf-8')
        title, lines = parse(text, tempo(args.bpm) if args.bpm is not None else None,
                             meter_value(args.meter) if args.meter is not None else None)
        first, lines = select_lines(lines, args.lines)
        if not 0 <= args.count_in <= 32:
            raise ValueError('--count-in must be from 0 to 32 beats')
        score = score_text(title, lines, first, args.count_in)
        with ExitStack() as cleanup:
            staged = []
            for target, audio in [(args.score, False), (args.wav, True)]:
                if target is None:
                    continue
                if target.is_dir():
                    raise ValueError(f'output path is a directory: {target}')
                with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
                    tmp_path = Path(tmp.name)
                cleanup.callback(tmp_path.unlink, missing_ok=True)
                if audio:
                    write_track(tmp_path, lines, args.count_in)
                else:
                    tmp_path.write_text(score, encoding='utf-8')
                staged.append((tmp_path, target))
            for tmp_path, target in staged:
                os.replace(tmp_path, target)
        if args.score is None:
            sys.stdout.write(score)
    except (OSError, ValueError, wave.Error) as exc:
        cli.exit(2, f'lantern-meter: {exc}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
