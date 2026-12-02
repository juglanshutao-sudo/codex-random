"""Trace written-order MusicXML tie endpoints. Durations and pitches stay rational."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby
import re


def decimal(text, field):
    value = (text or '').strip()
    if len(value) > 48 or not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)', value):
        raise ValueError(f'invalid {field}: {value!r}')
    return Fraction(value)


@dataclass
class Note:
    ref: str
    bar: int
    label: str
    index: int
    onset: Fraction
    absolute: Fraction
    duration: Fraction
    grace_order: int | None
    written: Fraction | None
    pitch: Fraction | None
    spelling: str
    voice: str
    staff: str
    instrument: str
    marks: dict

    def position(self):
        return self.bar, self.onset, self.grace_order is None, self.grace_order or 0

    def location(self):
        return dict(measure=self.label, ordinal=self.bar, note=self.index, quarter=str(self.onset),
                    duration=str(self.duration), grace_order=self.grace_order, pitch=self.spelling, sounding_semitone=(
                        str(self.pitch) if self.pitch is not None else None),
                    voice=self.voice or None, staff=self.staff, instrument=self.instrument or None)


def in_force(changes, at, default):
    return next((changes[k] for k in sorted(changes, reverse=True) if k <= at), default)


def read_part(part):
    """Order tied notes on a shared per-measure cursor, across MusicXML backup/forward."""
    notes = []
    count = 0
    divisions = None
    transpositions = {}
    bar_origin = Fraction()
    for bar, measure in enumerate(part.findall('measure'), 1):
        cursor = maximum = Fraction()
        chord_onset = None
        changes = {}
        transposes = defaultdict(dict)
        pending = []
        index = 0
        grace_counts = Counter()
        previous_grace = None
        for element in measure:
            if element.tag == 'attributes':
                if element.find('divisions') is not None:
                    value = decimal(element.findtext('divisions'), 'divisions')
                    if value <= 0:
                        raise ValueError('divisions must be positive')
                    changes[cursor] = value
                for trans in element.findall('transpose'):
                    amount = decimal(trans.findtext('chromatic'), 'chromatic transposition')
                    amount += 12 * decimal(trans.findtext('octave-change', '0'), 'octave-change')
                    scope = trans.get('number', '*')
                    transposes[scope][cursor] = (bar, cursor, scope != '*', amount)
                continue
            if element.tag not in ('backup', 'forward', 'note'):
                continue
            duration = Fraction()
            if element.find('grace') is None:
                dv = in_force(changes, cursor, divisions)
                if dv is None:
                    raise ValueError(f"{part.get('id')} measure {bar}: no divisions for duration")
                duration = decimal(element.findtext('duration'), 'duration') / dv
                if duration <= 0:
                    raise ValueError(f"{part.get('id')} measure {bar}: duration must be positive")
            if element.tag in ('forward', 'backup'):
                cursor += duration if element.tag == 'forward' else -duration
                if cursor < 0:
                    raise ValueError(f"{part.get('id')} measure {bar}: backup before beginning")
                maximum = max(maximum, cursor)
                chord_onset = None
                continue
            count += 1
            index += 1
            if element.find('chord') is not None:
                if chord_onset is None:
                    raise ValueError(f"{part.get('id')} measure {bar}: chord without a preceding note")
                onset = chord_onset
            else:
                onset = chord_onset = cursor
                cursor += duration
            maximum = max(maximum, onset + duration)
            marks = {'sound': element.findall('tie'), 'print': element.findall('notations/tied')}
            grace_order = None
            if element.find('grace') is not None:
                lane = (onset, element.findtext('voice', ''), element.findtext('staff', '1'))
                if element.find('chord') is not None and previous_grace is not None:
                    grace_order = previous_grace
                else:
                    grace_counts[lane] += 1
                    grace_order = grace_counts[lane]
            previous_grace = grace_order
            if any(marks.values()):
                pending.append((element, index, onset, duration, grace_order, marks))
        for el, i, onset, duration, grace_order, marks in pending:
            staff = el.findtext('staff', '1').strip()
            pitch = el.find('pitch')
            written, semitone, spelling = None, None, '(unpitched)'
            if pitch is not None:
                step = pitch.findtext('step')
                offsets = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
                if step not in offsets:
                    raise ValueError(f'invalid pitch step {step!r}')
                alter = decimal(pitch.findtext('alter', '0'), 'alter')
                octave = decimal(pitch.findtext('octave'), 'octave')
                initial = (0, Fraction(), False, 0)
                global_event = in_force(transposes['*'], onset, transpositions.get('*', initial))
                staff_event = in_force(transposes[staff], onset, transpositions.get(staff, initial))
                # A later global change supersedes earlier staff overrides. At
                # the same location the explicit staff setting is more specific.
                shift = max(global_event, staff_event)[-1]
                written = 12 * (octave + 1) + offsets[step] + alter
                semitone = written + shift
                accidental = {0: '', 1: '#', -1: 'b'}.get(alter, f'({alter})')
                spelling = f'{step}{accidental}{octave}'
            ref = f"{part.get('id')}/m{bar}/n{i}"
            instrument = el.find('instrument')
            notes.append(Note(ref, bar, measure.get('number','?'), i, onset, bar_origin + onset,
                              duration, grace_order, written, semitone, spelling, el.findtext('voice','').strip(), staff,
                              instrument.get('id','') if instrument is not None else '', marks))
        divisions = in_force(changes, maximum, divisions)
        for staff, series in transposes.items():
            if series:
                transpositions[staff] = series[max(series)]
        bar_origin += maximum
    return sorted(notes, key=lambda n: (*n.position(), n.index)), count


class Matcher:
    def __init__(self, channel, report, notes):
        self.channel = channel
        self.report = report
        self.notes = {n.ref: n for n in notes}
        self.open = defaultdict(list)
        self.uncertain = defaultdict(list)
        self.ambiguous_keys = set()

    def finding(self, code, ref, message, candidates=(), severity='error'):
        self.report['findings'].append(dict(code=code, severity=severity, channel=self.channel,
                                            at=ref, message=message, candidates=list(candidates)))

    def rank(self, chain, note):
        start = self.notes[chain['notes'][-1]]
        if start.instrument and note.instrument and start.instrument != note.instrument:
            return None
        return (bool(note.voice and note.voice == start.voice), start.staff == note.staff,
                start.absolute + start.duration == note.absolute)

    def match(self, key, requests, kind, ended):
        """Require a mutually unique best pairing. Keep unresolved unisons visible."""
        active = self.open[key]
        remaining = list(requests)
        # Endpoints left over after an ambiguous earlier stop have a known
        # cardinality, but none has a provable identity. Preserve that evidence.
        for pool in list(self.uncertain[key]):
            compatible = [n for n in remaining if any(self.rank(c, n) is not None
                                                      for c in pool['starts'])]
            if not compatible:
                continue
            self.ambiguous_keys.add(key)
            competing = [c for c in active if any(self.rank(c, n) is not None for n in compatible)]
            for chain in competing:
                active.remove(chain)
                chain['status'] = 'ambiguous'
                pool['starts'].append(chain)
                pool['count'] += 1
            for n in compatible:
                self.finding('ambiguous-' + kind, n.ref, 'Earlier ambiguous pairing affects this endpoint.',
                             [c['notes'][-1] for c in pool['starts'] if self.rank(c, n) is not None], 'review')
                remaining.remove(n)
            if kind == 'stop':
                pool['count'] -= len(compatible)
                if pool['count'] <= 0:
                    self.uncertain[key].remove(pool)
        while remaining:
            options = {}
            for note in remaining:
                scored = [(self.rank(chain, note), i) for i, chain in enumerate(active)]
                scored = [(rank, i) for rank, i in scored if rank is not None]
                if scored:
                    best = max(rank for rank, _ in scored)
                    options[note.ref] = [(i, rank) for rank, i in scored if rank == best]
                else:
                    options[note.ref] = []
            selected = []
            for note in remaining:
                opts = options[note.ref]
                if len(opts) != 1:
                    continue
                index, rank = opts[0]
                contested = any((i == index and score >= rank)
                                for other in remaining if other is not note
                                for i, score in options[other.ref])
                if not contested:
                    selected.append((note, index))
            if not selected:
                affected = set()
                for note in remaining:
                    indices = [i for i, _ in options[note.ref]]
                    if indices:
                        self.ambiguous_keys.add(key)
                        self.finding('ambiguous-' + kind, note.ref,
                                     'Multiple plausible endpoint assignments.',
                                     [active[i]['notes'][-1] for i in indices], 'review')
                        affected.update(indices)
                    else:
                        self.finding('orphan-' + kind, note.ref, 'No compatible earlier start.')
                if kind == 'stop' and affected:
                    starts = [active[i] for i in sorted(affected)]
                    for i in sorted(affected, reverse=True):
                        active.pop(i)['status'] = 'ambiguous'
                    consumed = sum(bool(options[n.ref]) for n in remaining)
                    if len(starts) > consumed:
                        self.uncertain[key].append(dict(starts=starts, count=len(starts)-consumed))
                break
            for note, index in selected:
                chain = active[index]
                remaining.remove(note)
                if kind == 'continue':
                    chain['waypoints'].append(note.ref)
                else:
                    origin = self.notes[chain['notes'][-1]]
                    relation = 'same spelling' if origin.spelling == note.spelling else (
                        'enharmonic' if origin.written == note.written else 'transposition')
                    compatible_count = sum(self.rank(c, note) is not None for c in active)
                    chain['links'].append(dict(start=origin.ref, stop=note.ref,
                        pitch_relation=relation, cross_staff=origin.staff != note.staff,
                        cross_voice=bool(origin.voice and note.voice and origin.voice != note.voice),
                        gap_quarters=str(note.absolute - origin.absolute - origin.duration),
                        matched_by='sole compatible start' if compatible_count == 1 else 'voice/staff/timing ranking'))
                    chain['notes'].append(note.ref)
                    chain['status'] = 'closed'
                    ended[(note.ref, key)] = chain
            if kind == 'stop':
                for _, index in sorted(selected, key=lambda x: x[1], reverse=True):
                    active.pop(index)

    def run(self, notes, playback_pass):
        endpoint_refs = defaultdict(list)
        available = Counter()
        surplus_stops = Counter()
        for _, group in groupby(notes, key=lambda n: n.position()):
            operations = defaultdict(list)
            for n in group:
                marks = n.marks[self.channel]
                if not marks:
                    continue
                if n.pitch is None:
                    self.finding('unpitched-mark', n.ref, 'Target has no encoded pitched identity.',
                                 severity='review')
                    continue
                by_number = defaultdict(list)
                for mark in marks:
                    times = mark.get('time-only')
                    if self.channel == 'sound' and times:
                        values = [v.strip() for v in times.split(',')]
                        if not all(v.isdecimal() and int(v) > 0 for v in values):
                            raise ValueError(f'{n.ref}: invalid time-only list')
                        if playback_pass not in [int(x) for x in values]:
                            continue
                    number = mark.get('number', '1') if self.channel == 'print' else ''
                    by_number[number].append(mark.get('type'))
                for number, kinds in by_number.items():
                    if any(kind not in ('start','stop','continue','let-ring') for kind in kinds):
                        raise ValueError(f'{n.ref}: unknown tie type {kinds}')
                    if self.channel == 'sound' and not set(kinds) <= {'start','stop'}:
                        raise ValueError(f'{n.ref}: invalid sound tie type')
                    if self.channel == 'print' and 'start' in kinds and 'stop' in kinds and kinds.index('start') < kinds.index('stop'):
                        self.report['special'].append(dict(kind='one-note', at=n.ref, number=number))
                        kinds = [k for k in kinds if k not in ('start','stop')]
                    key = (n.pitch, number)
                    for kind in dict.fromkeys(kinds):
                        if kinds.count(kind) > 1:
                            self.finding('duplicate-mark', n.ref, f'Duplicate {kind} marker.')
                        if kind == 'let-ring':
                            self.report['special'].append(dict(kind='let-ring', at=n.ref, number=number))
                        else:
                            operations[(kind, key)].append(n)
                            if kind in ('start', 'stop'):
                                endpoint_refs[(kind, key)].append(n.ref)
            # Stops at an onset cannot consume starts at that same or a later onset.
            # Ignore staff/instrument identity here to obtain a proven lower bound.
            for (kind, key), requests in operations.items():
                if kind == 'stop':
                    paired = min(available[key], len(requests))
                    available[key] -= paired
                    surplus_stops[key] += len(requests) - paired
            for (kind, key), requests in operations.items():
                if kind == 'start':
                    available[key] += len(requests)
            ended = {}
            for kind in ('continue', 'stop'):
                for (op, key), requests in operations.items():
                    if op == kind:
                        self.match(key, requests, kind, ended)
            for (op, key), starts in operations.items():
                if op != 'start':
                    continue
                for note in starts:
                    chain = ended.get((note.ref, key))
                    if chain is None:
                        chain = dict(channel=self.channel, number=key[1] or None,
                                     notes=[note.ref], waypoints=[], links=[])
                        self.report['chains'].append(chain)
                    chain['status'] = 'open'
                    self.open[key].append(chain)
        for chains in self.open.values():
            for chain in chains:
                chain['status'] = 'dangling'
                self.finding('dangling-start', chain['notes'][-1], 'No later matching stop.')
        # Net unmatched endpoints form a lower bound even when assigning the
        # surplus to a particular member would fabricate editorial evidence.
        for key in sorted(self.ambiguous_keys):
            starts = endpoint_refs[('start', key)]
            stops = endpoint_refs[('stop', key)]
            for kind, count, refs in [('start', available[key], starts),
                                      ('stop', surplus_stops[key], stops)]:
                if count:
                    self.finding('unmatched-' + kind + '-count', refs[0],
                                 f'Group has {len(starts)} starts and {len(stops)} stops. '
                                 f'In score order at least {count} {kind} endpoint(s) are unmatched. '
                                 'The location identifies the group, not the surplus note.', refs)



def audit(root, playback_pass=1):
    if root.tag != 'score-partwise':
        raise ValueError('expected a MusicXML score-partwise root')
    parts = root.findall('part')
    ids = [p.get('id') for p in parts]
    if not parts or not all(ids) or len(ids) != len(set(ids)):
        raise ValueError('expected one or more parts with unique IDs')
    report = dict(format_version=1, playback_pass=playback_pass, parts={}, locations={},
                  chains=[], comparison=[], special=[], findings=[])
    for part in parts:
        notes, count = read_part(part)
        report['parts'][part.get('id')] = dict(measures=len(part.findall('measure')), notes=count)
        report['locations'].update((n.ref, n.location()) for n in notes)
        for channel in ('sound', 'print'):
            Matcher(channel, report, notes).run(notes, playback_pass)
    edges = defaultdict(Counter)
    for chain in report['chains']:
        for start, stop in zip(chain['notes'], chain['notes'][1:]):
            edges[(start, stop)][chain['channel']] += 1
    for (start, stop), counts in edges.items():
        status = ('both' if counts['print'] == counts['sound'] else
                  'print-only' if not counts['sound'] else
                  'sound-only' if not counts['print'] else 'count-difference')
        report['comparison'].append(dict(start=start, stop=stop, sound=counts['sound'],
                                         print=counts['print'], status=status))
        if status != 'both':
            report['findings'].append(dict(code=status, severity='review', channel='comparison',
                                           at=start, candidates=[stop], message='Compare sounding and engraved markings.'))
    return report
