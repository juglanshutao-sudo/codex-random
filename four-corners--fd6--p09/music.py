"""Shared movable-degree score, rhythm and spelled major-key definitions."""
from pathlib import Path
import re
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
PARTS = ('treble', 'alto', 'tenor', 'bass')
ENTRIES = {'tenor': 5, 'bass': 6, 'treble': 7, 'alto': 8}
SYLLABLES = ('fa', 'sol', 'la', 'fa', 'sol', 'la', 'mi')
MAJOR = (0, 2, 4, 5, 7, 9, 11)
# Reference MIDI pitch and circle-of-fifths signature count.
KEYS = {'D3': (50, 2), 'Eb3': (51, -3), 'E3': (52, 4), 'F3': (53, -1),
        'Gb3': (54, -6), 'F#3': (54, 6), 'G3': (55, 1),
        'Ab3': (56, -4), 'A3': (57, 3)}
LENGTHS = {'e': 1, 'q': 2, 'dq': 3, 'h': 4, 'w': 8}


class Note(NamedTuple):
    degree: int | None
    ticks: int
    onset: int


def load_score(path=ROOT / 'tune.txt'):
    bars = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('|')
        if len(cells) != len(PARTS):
            raise ValueError(f'Bar {len(bars)+1} needs four parts')
        bar = {}
        for part, cell in zip(PARTS, cells):
            notes, onset = [], 0
            for token in cell.split():
                match = re.fullmatch(r'(R|-?\d+)(dq|e|q|h|w)', token)
                if not match:
                    raise ValueError(f'Bad token {token} in {part}, bar {len(bars)+1}')
                pitch, length = match.groups()
                ticks = LENGTHS[length]
                if pitch == 'R' and ticks != 8:
                    raise ValueError('This edition supports whole-bar rests only')
                notes.append(Note(None if pitch == 'R' else int(pitch), ticks, onset))
                onset += ticks
            if onset != 8:
                raise ValueError(f'{part}, bar {len(bars)+1} has {onset}/8 ticks')
            bar[part] = notes
        bars.append(bar)
    if len(bars) != 16:
        raise ValueError('This edition requires 16 bars')
    return bars


def midi(degree, key):
    octaves, index = divmod(degree - 1, 7)
    return KEYS[key][0] + 12 * octaves + MAJOR[index]


def syllable(degree):
    return SYLLABLES[(degree - 1) % 7]


def staff_step(degree, part, key):
    """Diatonic steps from bottom line. Tenor reads an octave up."""
    tonic = 21 + 'CDEFGAB'.index(key[0])
    bottom = 18 if part == 'bass' else 30  # G2 or E4
    return tonic + degree - 1 + (7 if part == 'tenor' else 0) - bottom
