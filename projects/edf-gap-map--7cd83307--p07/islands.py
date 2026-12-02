"""Recover the acquisition timeline in a seekable 16-bit EDF+ recording."""
import argparse
import csv
import io
import json
import re
import sys
from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime, timedelta
from fractions import Fraction
from typing import BinaryIO


class FormatError(ValueError):
    """The file cannot support the requested timeline."""


def seconds(value):
    """Represent exact seconds as a finite decimal when possible."""
    value = Fraction(value)
    denominator = value.denominator
    twos = fives = 0
    while denominator % 2 == 0:
        denominator //= 2
        twos += 1
    while denominator % 5 == 0:
        denominator //= 5
        fives += 1
    if denominator != 1:
        return str(value)
    places = max(twos, fives)
    if places == 0:
        return str(value.numerator)
    digits = str(abs(value.numerator) * 2 ** (places - twos) * 5 ** (places - fives))
    digits = digits.zfill(places + 1)
    return ('-' if value < 0 else '') + digits[:-places] + '.' + digits[-places:]


def field_int(field, name):
    clean = field.rstrip(b' ')
    if re.fullmatch(rb'-?[0-9]+', clean) is None:
        raise FormatError(f'invalid integer in {name}')
    return int(clean)


def tal_number(raw, signed, location):
    pattern = rb'[+-][0-9]+(?:\.[0-9]+)?' if signed else rb'[0-9]+(?:\.[0-9]+)?'
    if re.fullmatch(pattern, raw) is None:
        raise FormatError(f'{location}: invalid TAL number')
    return Fraction(raw.decode('ascii'))


def tals(payload, location):
    """Yield (onset, duration, descriptions) and enforce consecutive NUL-terminated TALs."""
    offset = 0
    while offset < len(payload):
        if payload[offset] == 0:
            if any(payload[offset:]):
                raise FormatError(f'{location}: annotation following padding')
            return
        end = payload.find(b'\0', offset)
        if end < 0 or payload[end - 1] != 20:
            raise FormatError(f'{location}: unterminated TAL')
        fields = payload[offset:end - 1].split(b'\x14')
        stamp = fields[0].split(b'\x15')
        if len(stamp) > 2:
            raise FormatError(f'{location}: extra duration field')
        onset = tal_number(stamp[0], True, location)
        duration = tal_number(stamp[1], False, location) if len(stamp) == 2 else None
        labels = []
        for raw in fields[1:]:
            if any(byte < 32 and byte not in (9, 10, 13) for byte in raw):
                raise FormatError(f'{location}: reserved byte in annotation')
            try:
                labels.append(raw.decode('utf-8'))
            except UnicodeDecodeError as error:
                raise FormatError(f'{location}: invalid UTF-8 annotation') from error
        yield onset, duration, labels
        offset = end + 1


@dataclass(frozen=True)
class Signal:
    label: str
    samples: int
    offset: int

    @property
    def annotation(self):
        return self.label == 'EDF Annotations'


@dataclass
class Timeline:
    mode: str
    origin: datetime
    duration: Fraction
    signals: list
    starts: list
    events: list

    def spans(self):
        if not self.starts:
            return
        first = 0
        for record in range(1, len(self.starts)):
            end = self.starts[record - 1] + self.duration
            if self.starts[record] > end:
                yield 'recorded', self.starts[first], end, first, record - 1
                yield 'gap', end, self.starts[record], None, None
                first = record
        yield 'recorded', self.starts[first], self.starts[-1] + self.duration, first, len(self.starts) - 1

    def signal_count(self, signal):
        if not 0 <= signal < len(self.signals) or self.signals[signal].annotation:
            raise ValueError('select an ordinary signal ID from summary')
        return self.signals[signal].samples

    def clock(self, value):
        whole = value // 1
        try:
            base = (self.origin + timedelta(seconds=whole)).isoformat()
        except (OverflowError, ValueError):
            return None
        rest = value - whole
        if rest == 0:
            return base
        suffix = seconds(rest)
        return base + (suffix[1:] if suffix.startswith('0.') else f' [+{suffix} s]')

    def sample(self, signal, index):
        n = self.signal_count(signal)
        if not 0 <= index < len(self.starts) * n:
            raise ValueError('sample index outside recorded samples')
        record, local = divmod(index, n)
        onset = self.starts[record] + local * self.duration / n
        return dict(status='recorded', signal=signal, sample=index, record=record,
                    sample_in_record=local, elapsed_s=seconds(onset),
                    local_clock=self.clock(onset), offset_s='0')

    def locate(self, signal, time):
        n = self.signal_count(signal)
        record = bisect_right(self.starts, time) - 1
        if record < 0:
            return dict(status='before' if self.starts else 'empty')
        end = self.starts[record] + self.duration
        if time >= end:
            if record == len(self.starts) - 1:
                return dict(status='after')
            return dict(status='gap', start_s=seconds(end), end_s=seconds(self.starts[record + 1]))
        relative = time - self.starts[record]
        local = relative * n // self.duration
        result = self.sample(signal, record * n + local)
        result['offset_s'] = seconds(relative - local * self.duration / n)
        return result


def read_origin(fixed):
    try:
        short = re.fullmatch(rb'([0-9]{2})\.([0-9]{2})\.([0-9]{2}|yy)', fixed[168:176])
        clock = re.fullmatch(rb'([0-9]{2})\.([0-9]{2})\.([0-9]{2})', fixed[176:184])
        if short is None or clock is None:
            raise ValueError
        day, month = map(int, short.groups()[:2])
        hour, minute, second = map(int, clock.groups())
        code = short[3]
        year = None if code == b'yy' else (1900 if int(code) >= 85 else 2000) + int(code)
        recording = fixed[88:168].split()
        if len(recording) >= 2 and recording[0] == b'Startdate' and recording[1] != b'X':
            full = re.fullmatch(rb'([0-9]{2})-([A-Z]{3})-([0-9]{4})', recording[1])
            months = b'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()
            if full is None or int(full[1]) != day or months.index(full[2]) + 1 != month:
                raise ValueError
            full_year = int(full[3])
            if (year is None and full_year <= 2084) or (year is not None and full_year != year):
                raise ValueError
            year = full_year
        if year is None:
            raise ValueError
        return datetime(year, month, day, hour, minute, second)
    except (ValueError, UnicodeDecodeError) as error:
        raise FormatError('invalid or inconsistent header date/time') from error


def read_timeline(file: BinaryIO):
    file.seek(0)
    fixed = file.read(256)
    if len(fixed) != 256 or fixed[:8] != b'0       ':
        raise FormatError('expected a complete 16-bit EDF header')
    mode = fixed[192:197]
    if mode not in (b'EDF+C', b'EDF+D'):
        raise FormatError('missing EDF+C/EDF+D timekeeping declaration; gaps unknown')
    ns = field_int(fixed[252:256], 'number of signals')
    header_size = field_int(fixed[184:192], 'header size')
    if ns < 1 or header_size != 256 + 256 * ns:
        raise FormatError('signal count and header size disagree')
    declared = field_int(fixed[236:244], 'record count')
    raw_duration = fixed[244:252].rstrip()
    if not re.fullmatch(rb'(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', raw_duration):
        raise FormatError('invalid record duration')
    duration = Fraction(raw_duration.decode('ascii'))
    if duration <= 0:
        raise FormatError('zero-duration point or annotation-only EDF+ has no sampled spans')
    if declared < -1:
        raise FormatError('invalid declared record count')
    header = file.read(256 * ns)
    if len(header) != 256 * ns:
        raise FormatError('truncated signal header')
    counts = ns * 216
    signals = []
    stride = 0
    for index in range(ns):
        raw = header[index * 16:(index + 1) * 16]
        if any(b < 32 or b > 126 for b in raw):
            raise FormatError(f'invalid signal label {index}')
        n = field_int(header[counts + index * 8:counts + (index + 1) * 8], 'samples per record')
        if n <= 0:
            raise FormatError('signals require positive sample counts')
        signals.append(Signal(raw.decode('ascii').rstrip(), n, stride))
        stride += 2 * n
    tracks = [(i, s) for i, s in enumerate(signals) if s.annotation]
    if not tracks:
        raise FormatError('missing EDF Annotations signal')
    if len(tracks) == len(signals):
        raise FormatError('annotation-only recording has no ordinary sample timeline')
    origin = read_origin(fixed)
    file.seek(0, io.SEEK_END)
    records, tail = divmod(file.tell() - header_size, stride)
    if tail or declared not in (-1, records):
        raise FormatError(f'data record length/count mismatch: {records} complete, {tail} trailing bytes')
    starts = []
    events = []
    for record in range(records):
        for channel, signal in tracks:
            location = f'record {record}, signal {channel}'
            file.seek(header_size + record * stride + signal.offset)
            payload = file.read(2 * signal.samples)
            if len(payload) != 2 * signal.samples:
                raise FormatError(f'{location}: truncated annotation signal')
            lists = tals(payload, location)
            if channel == tracks[0][0]:
                first = next(lists, None)
                if first is None or not first[2] or first[2][0] != '' or first[1] is not None:
                    raise FormatError(f'{location}: missing valid timekeeping annotation')
                onset = first[0]
                if record == 0 and not 0 <= onset < 1:
                    raise FormatError('first record must start in the header second')
                if starts:
                    delta = onset - starts[-1] - duration
                    if delta < 0 or (mode == b'EDF+C' and delta):
                        raise FormatError(f'{location}: overlap or inconsistent continuous clock')
                starts.append(onset)
                events.extend((record, channel, onset, None, label) for label in first[2][1:] if label)
            for onset, event_duration, labels in lists:
                events.extend((record, channel, onset, event_duration, label) for label in labels if label)
    return Timeline(mode.decode('ascii'), origin, duration, signals, starts, events)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    for cmd, help_text in [('summary', 'inspect clocks, rates and counts as JSON'),
                           ('spans', 'export recorded islands and gaps as CSV'),
                           ('events', 'export named annotations from all tracks as CSV'),
                           ('alignment', 'compare per-event sample alignment with a packed timeline as CSV'),
                           ('sample', 'map a zero-based signal sample to elapsed time'),
                           ('time', 'locate an elapsed second in a signal')]:
        sub = subs.add_parser(cmd, help=help_text)
        sub.add_argument('file', help='local 16-bit EDF+C or EDF+D file')
        if cmd in ('sample', 'time', 'alignment'):
            sub.add_argument('signal', type=int, help='zero-based signal ID from summary')
        if cmd in ('sample', 'time'):
            sub.add_argument('value', help='zero-based sample' if cmd == 'sample' else 'decimal or rational seconds')
    argv = sys.argv[1:]
    # argparse recognizes negative integers/decimals as positionals, but classifies
    # fractions and scientific notation as options. Mark the final numeric token.
    if len(argv) == 4 and argv[0] == 'time' and re.match(r'^-(?:[0-9]|\.)', argv[-1]):
        argv.insert(-1, '--')
    args = parser.parse_args(argv)
    try:
        with open(args.file, 'rb') as stream:
            t = read_timeline(stream)
        csvout = csv.writer(sys.stdout)
        if args.command == 'spans':
            csvout.writerow(['kind', 'start_s', 'end_s_exclusive', 'duration_s', 'first_record', 'last_record'])
            for kind, start, end, first, last in t.spans():
                csvout.writerow([kind, seconds(start), seconds(end), seconds(end - start), first, last])
        elif args.command == 'alignment':
            n = t.signal_count(args.signal)
            csvout.writerow(['event_id', 'storage_record', 'annotation_track', 'onset_s',
                             'signal', 'clock_status', 'clock_sample', 'packed_status', 'packed_sample'])
            for event_id, (rec, track, onset, _, _) in enumerate(t.events):
                actual = t.locate(args.signal, onset)
                packed_index = (onset - t.starts[0]) * n // t.duration
                if packed_index < 0:
                    packed = 'before'
                elif packed_index >= n * len(t.starts):
                    packed = 'after'
                else:
                    packed = 'recorded'
                csvout.writerow([event_id, rec, track, seconds(onset), args.signal,
                                 actual['status'], actual.get('sample'), packed,
                                 packed_index if packed == 'recorded' else None])
        elif args.command == 'events':
            csvout.writerow(['record', 'signal', 'onset_s', 'duration_s', 'annotation'])
            for rec, channel, onset, dur, label in t.events:
                csvout.writerow([rec, channel, seconds(onset), None if dur is None else seconds(dur), label])
        else:
            if args.command == 'summary':
                recorded = len(t.starts) * t.duration
                width = t.starts[-1] + t.duration - t.starts[0] if t.starts else Fraction(0)
                result = dict(format=t.mode, header_local_clock=t.origin.isoformat(),
                              records=len(t.starts), record_duration_s=seconds(t.duration),
                              recorded_s=seconds(recorded), gap_s=seconds(width - recorded),
                              named_annotations=len(t.events),
                              signals=[dict(id=i, label=s.label, samples_per_record=s.samples,
                                            rate_hz=seconds(s.samples / t.duration))
                                       for i, s in enumerate(t.signals) if not s.annotation])
            elif args.command == 'sample':
                result = t.sample(args.signal, int(args.value))
            else:
                result = t.locate(args.signal, Fraction(args.value))
            print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, ZeroDivisionError) as error:
        parser.exit(2, f'record-islands: {error}\n')


if __name__ == '__main__':
    main()
