#!/usr/bin/env python3
"""Audit written and sounding pitch in a partwise MusicXML document."""
import argparse
import csv
import sys
import zipfile
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

STEPS = 'CDEFGAB'
NATURALS = (0, 2, 4, 5, 7, 9, 11)
MAX_XML = 32 * 1024 * 1024
EVENT_FIELDS = ('part', 'part_name', 'measure_index', 'measure', 'quarter_onset',
                'note_index', 'staff', 'voice', 'kind', 'chord', 'written', 'concert',
                'semitone_C4_60', 'shift', 'spelling', 'declaration', 'source')
CHANGE_FIELDS = ('part', 'part_name', 'measure_index', 'measure', 'quarter_onset',
                 'staff', 'chromatic', 'diatonic', 'octave_change', 'shift', 'source')


class ScoreError(ValueError):
    pass


def xml_root(raw):
    root = ET.fromstring(raw)
    for el in root.iter():
        el.tag = el.tag.rsplit('}', 1)[-1]
    return root


def load_score(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            def read_member(name):
                info = archive.getinfo(name)
                if info.file_size > MAX_XML:
                    raise ScoreError('MXL member exceeds 32 MiB')
                return archive.read(info)
            container = xml_root(read_member('META-INF/container.xml'))
            first = container.find('rootfiles/rootfile')
            if first is None or not first.get('full-path'):
                raise ScoreError('MXL container is missing its first score rootfile')
            return xml_root(read_member(first.get('full-path')))
    if path.stat().st_size > MAX_XML:
        raise ScoreError('XML exceeds 32 MiB')
    return xml_root(path.read_bytes())


def number(text, label, integer=False):
    try:
        return int(text) if integer else Fraction(text)
    except (ValueError, TypeError, ZeroDivisionError):
        raise ScoreError(f'invalid or missing {label}: {text!r}') from None


def positive(text, label, integer=False):
    value = number(text, label, integer)
    if value <= 0:
        raise ScoreError(f'{label} must be positive')
    return value


@dataclass(frozen=True)
class Interval:
    chromatic: Fraction = Fraction(0)
    diatonic: int | None = None
    octaves: int = 0
    source: str = ''
    scope: str = 'undeclared'
    double_octaves: int = 0

    @property
    def shift(self):
        return self.chromatic + 12 * self.octaves


def octave_doubling(declaration):
    doubles = declaration.findall('double')
    if not doubles:
        return 0
    if len(doubles) != 1:
        raise ScoreError('transpose allows only one double element')
    double = doubles[0]
    if len(double) or (double.text or '').strip():
        raise ScoreError('double element must be empty')
    if double.attrib.keys() - {'above'}:
        raise ScoreError('double accepts only the above attribute')
    above = double.get('above', 'no').strip()
    if above not in ('yes', 'no'):
        raise ScoreError('double above must be yes or no')
    return 1 if above == 'yes' else -1


def pitch_label(step, alter, octave):
    signs = {-2: 'bb', -1: 'b', 0: '', 1: '#', 2: '##'}
    sign = signs.get(alter)
    if sign is None:
        sign = f'({alter if alter < 0 else "+" + str(alter)})'
    return f'{step}{sign}{octave}'


def translate(pitch, interval):
    step = pitch.findtext('step')
    if step not in tuple(STEPS):
        raise ScoreError(f'invalid or missing pitch step: {step!r}')
    index = STEPS.index(step)
    octave = number(pitch.findtext('octave'), 'pitch octave', True)
    alteration = number(pitch.findtext('alter', '0'), 'pitch alter')
    written = pitch_label(step, alteration, octave)
    sound = 12 * (octave + 1) + NATURALS[index] + alteration + interval.shift
    if interval.diatonic is not None or interval.chromatic == 0:
        out_octave, out_index = divmod(7 * (octave + interval.octaves) + index
                                       + (interval.diatonic or 0), 7)
        spelling = 'diatonic' if interval.diatonic is not None else 'preserved'
    else:
        midi_octave, remainder = divmod(sound, 12)
        out_octave = int(midi_octave) - 1
        out_index = max(i for i, natural in enumerate(NATURALS) if natural <= remainder)
        spelling = 'chromatic-fallback'
    out_alter = sound - 12 * (out_octave + 1) - NATURALS[out_index]
    letter = STEPS[out_index]
    result = dict(written=written, concert=pitch_label(letter, out_alter, out_octave),
                  semitone_C4_60=sound, spelling=spelling)
    if interval.double_octaves:
        result['double_concert'] = pitch_label(letter, out_alter, out_octave + interval.double_octaves)
        result['double_semitone_C4_60'] = sound + 12 * interval.double_octaves
    return result


def display_name(element):
    symbols = {'flat': '♭', 'sharp': '♯', 'natural': '♮'}
    return ''.join(symbols.get(child.text, child.text) if child.tag == 'accidental-text'
                   else child.text or '' for child in element if child.text)


def measure_divisions(measure, inherited):
    """Locate score-time-zero declarations even when a later voice encodes them."""
    if measure.find('attributes/divisions') is None:
        return inherited
    ticks = Fraction(0)
    boundary = set()
    interior = set()
    for item in measure:
        if item.tag == 'attributes':
            for declaration in item.findall('divisions'):
                values = boundary if ticks == 0 else interior
                values.add(positive(declaration.text, 'divisions'))
        elif item.tag in ('backup', 'forward'):
            duration = positive(item.findtext('duration'), f'{item.tag} duration')
            ticks += duration if item.tag == 'forward' else -duration
        elif item.tag == 'note' and item.find('chord') is None and item.find('grace') is None:
            ticks += positive(item.findtext('duration'), 'note duration')
        if ticks < 0:
            raise ScoreError('backup crosses start of measure')
    if len(boundary) > 1:
        raise ScoreError('conflicting divisions declarations at measure start')
    scale = next(iter(boundary), inherited)
    if interior - {scale}:
        raise ScoreError('mid-measure divisions change unsupported; normalize divisions first')
    return scale


def measure_items(measure, divisions, prefix):
    divisions = measure_divisions(measure, divisions)
    cursor = Fraction(0)
    anchor = None
    items = []
    note_index = 0
    for item_index, item in enumerate(measure, 1):
        if item.tag == 'attributes':
            for index, declaration in enumerate(item.findall('transpose'), 1):
                staff_text = declaration.get('number')
                staff = positive(staff_text, 'transpose staff', True) if staff_text else None
                diatonic_text = declaration.findtext('diatonic')
                interval = Interval(number(declaration.findtext('chromatic'), 'chromatic'),
                                    number(diatonic_text, 'diatonic', True) if diatonic_text is not None else None,
                                    number(declaration.findtext('octave-change', '0'), 'octave change', True),
                                    f'{prefix}:x{item_index}.{index}', 'staff' if staff else 'part',
                                    octave_doubling(declaration))
                items.append((cursor, 1 if staff else 0, (staff, interval)))
        elif item.tag == 'print':
            display = item.find('part-name-display')
            if display is not None:
                items.append((cursor, -1, display_name(display)))
        elif item.tag in ('backup', 'forward'):
            length = positive(item.findtext('duration'), f'{item.tag} duration') / divisions
            cursor += length if item.tag == 'forward' else -length
            if cursor < 0:
                raise ScoreError('backup crosses start of measure')
            anchor = None
        elif item.tag == 'note':
            note_index += 1
            voice = item.findtext('voice', '1')
            staff = positive(item.findtext('staff', '1'), 'note staff', True)
            grace = item.find('grace') is not None
            chord = item.find('chord') is not None
            if chord:
                if anchor is None or voice != anchor[1]:
                    raise ScoreError('chord member has no preceding anchor in its voice')
                onset = anchor[0]
            else:
                onset = cursor
                anchor = (onset, voice)
            duration = 0 if grace else positive(item.findtext('duration'), 'note duration') / divisions
            if not chord:
                cursor += duration
            pitch = item.find('pitch')
            if pitch is not None:
                kind = 'grace' if grace else 'cue' if item.find('cue') is not None else 'note'
                items.append((onset, 2, (note_index, staff, voice, kind, chord, pitch)))
            elif item.find('rest') is None and item.find('unpitched') is None:
                raise ScoreError(f'note {note_index} lacks pitch, rest, or unpitched')
    return divisions, sorted(items, key=lambda e: e[:2])


def audit(root):
    if root.tag != 'score-partwise':
        raise ScoreError(f'expected score-partwise, found {root.tag}')
    names = {}
    for p in root.findall('part-list/score-part'):
        name = p.findtext('part-name') or ''
        display = p.find('part-name-display')
        if display is not None and display_name(display):
            name = display_name(display)
        names[p.get('id')] = name
    events, changes = [], []
    for part in root.findall('part'):
        pid = part.get('id')
        if pid not in names:
            raise ScoreError(f'part {pid!r} has no score-part in the part-list')
        part_name = names[pid]
        default = Interval()
        staff_intervals = {}
        divisions = Fraction(1)
        for mi, measure in enumerate(part.findall('measure'), 1):
            label = measure.get('number', '')
            try:
                divisions, items = measure_items(measure, divisions, f'{pid}:m{mi}')
                at_scope = set()
                for onset, priority, value in items:
                    if priority == -1:
                        part_name = value
                        continue
                    base = dict(part=pid, part_name=part_name, measure_index=mi,
                                measure=label, quarter_onset=str(onset))
                    if priority < 2:
                        staff, interval = value
                        if (onset, staff) in at_scope:
                            raise ScoreError(f'multiple declarations for the same staff scope at {onset}')
                        at_scope.add((onset, staff))
                        if staff is None:
                            default = interval
                            staff_intervals.clear()
                        else:
                            staff_intervals[staff] = interval
                        change = dict(**base, staff=staff or 'all', chromatic=interval.chromatic,
                                      diatonic=interval.diatonic, octave_change=interval.octaves,
                                      shift=interval.shift, source=interval.source)
                        if interval.double_octaves:
                            change['double_direction'] = 'above' if interval.double_octaves == 1 else 'below'
                        changes.append(change)
                    else:
                        ni, staff, voice, kind, chord, pitch = value
                        interval = staff_intervals.get(staff, default)
                        events.append(dict(**base, note_index=ni, staff=staff, voice=voice, kind=kind,
                                           chord=int(chord), **translate(pitch, interval), shift=interval.shift,
                                           declaration=interval.scope, source=interval.source))
            except ScoreError as err:
                raise ScoreError(f'{pid}, measure {label!r} (index {mi}): {err}') from err
    if not root.findall('part'):
        raise ScoreError('score contains no parts')
    return events, changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('score', type=Path, help='partwise MusicXML (.xml, .musicxml, or compressed .mxl)')
    parser.add_argument('--changes', action='store_true', help='output declaration ledger instead of note events')
    parser.add_argument('--part', help='include only the given XML part ID')
    parser.add_argument('--doubling-columns', action='store_true',
                        help='always append octave-doubling columns, even for undoubled scores')
    args = parser.parse_args()
    try:
        root = load_score(args.score)
        if args.part and args.part not in [part.get('id') for part in root.findall('part')]:
            raise ScoreError(f'unknown part ID {args.part!r}')
        events, changes = audit(root)
    except (OSError, ValueError, KeyError, ET.ParseError, zipfile.BadZipFile, RuntimeError) as err:
        parser.exit(2, f'concert-page: {err}\n')
    if args.part:
        changes = [row for row in changes if row['part'] == args.part]
        events = [row for row in events if row['part'] == args.part]
    fields = CHANGE_FIELDS if args.changes else EVENT_FIELDS
    if args.doubling_columns or any('double_direction' in change for change in changes):
        fields += ('double_direction',) if args.changes else ('double_concert', 'double_semitone_C4_60')
    rows = changes if args.changes else events
    writer = csv.DictWriter(sys.stdout, fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)


if __name__ == '__main__':
    main()
