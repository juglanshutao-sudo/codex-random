#!/usr/bin/env python3
"""Index miniSEED3 record envelopes and report source-specific coverage evidence."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

from clock_axis import NS, utc_start, utc_label
from window_report import parse_endpoint, window_ledger, write_csv

HEADER = struct.Struct('<2sBBIHHBBBBdIIBBHI')
FRAME_LIMIT = 64 * 1024 * 1024
SAMPLE_WIDTH = {1: 2, 3: 4, 4: 4, 5: 8}


def make_crc_table():
    table = []
    for value in range(256):
        for _ in range(8):
            value = (value >> 1) ^ (0x82f63b78 if value & 1 else 0)
        table.append(value)
    return table


CRC_TABLE = make_crc_table()


def crc32c(data):
    crc = 0xffffffff
    for value in data:
        crc = CRC_TABLE[(crc ^ value) & 255] ^ (crc >> 8)
    return crc ^ 0xffffffff


def record_crc(header, body):
    return crc32c(header[:28] + bytes(4) + header[32:] + body)


@dataclass
class Interval:
    index: int
    source: str
    start: int
    end: Fraction
    period: Fraction
    digest: str


def inspect_record(header, body, index, path, offset):
    (_, _, flags, ns, year, doy, hour, minute, sec, encoding, rate,
     samples, stored_crc, publication, n_sid, n_extra, n_payload) = HEADER.unpack(header)
    actual_crc = record_crc(header, body)
    record = dict(index=index, file=str(path), offset=offset, length=len(header) + len(body),
                  encoding=encoding, samples=samples, rate_or_period=rate if math.isfinite(rate) else None,
                  publication_version=publication, flags=flags, timing_quality=None,
                  payload_bytes=n_payload, extra_header_bytes=n_extra,
                  crc_stored=f'{stored_crc:08x}', crc_computed=f'{actual_crc:08x}',
                  source=None, start_utc=None, end_exclusive_utc=None, issues=[])
    issues = record['issues']
    if actual_crc != stored_crc:
        issues.append('crc_mismatch')
    try:
        sid = body[:n_sid].decode('ascii')
        if not sid or any(not (33 <= ord(c) < 127) for c in sid):
            raise ValueError()
        record['source'] = sid
    except (ValueError, UnicodeError):
        issues.append('invalid_identifier')
    if n_extra:
        try:
            extras = json.loads(body[n_sid:n_sid + n_extra].decode('utf8'))
            if not isinstance(extras, dict):
                raise ValueError()
            fdsn = extras.get('FDSN')
            timing = fdsn.get('Time') if isinstance(fdsn, dict) else None
            if isinstance(timing, dict):
                quality = timing.get('Quality')
                if quality is not None and (type(quality) is not int or not 0 <= quality <= 100):
                    issues.append('invalid_timing_quality')
                else:
                    record['timing_quality'] = quality
        except (ValueError, RecursionError):
            issues.append('invalid_extra_json')
    try:
        start = utc_start(year, doy, hour, minute, sec, ns)
        record['start_utc'] = utc_label(start)
    except (ValueError, OverflowError):
        issues.append('unsupported_utc')
    if not math.isfinite(rate) or (samples and rate == 0):
        issues.append('invalid_rate')
    if samples and not n_payload:
        issues.append('absent_payload')
    width = SAMPLE_WIDTH.get(encoding)
    record['payload_check'] = 'header_only'
    if width:
        capacity = n_payload // width
        record['payload_sample_capacity'] = capacity
        record['payload_check'] = 'fixed_width_capacity'
        if samples > capacity:
            issues.append('sample_count_exceeds_payload')
    interval = None
    if samples and not issues:
        rate_value = Fraction.from_float(rate)
        period = NS / rate_value if rate > 0 else -rate_value * NS
        end = start + samples * period
        try:
            record['end_exclusive_utc'] = utc_label(end)
            record['period_ns'] = str(period)
            record['duration_ns'] = str(period * samples)
            interval = Interval(index, sid, start, end, period, hashlib.sha256(header + body).hexdigest())
        except (ValueError, OverflowError):
            issues.append('unsupported_interval_end')
    record['coverage_status'] = 'excluded' if issues else ('indexed' if samples else 'no_samples')
    return record, interval


def scan_file(path, records, intervals, problems):
    offset = 0
    with path.open('rb') as src:
        while True:
            header = src.read(HEADER.size)
            if not header:
                if not offset:
                    problems.append(dict(file=str(path), offset=0, reason='empty_input'))
                break
            if len(header) != HEADER.size:
                reason = 'truncated_header'
            elif header[:3] != b'MS\x03':
                reason = 'invalid_signature'
            else:
                sizes = HEADER.unpack(header)[-3:]
                length = sum(sizes)
                if length + HEADER.size > FRAME_LIMIT:
                    reason = 'record_size_limit'
                else:
                    body = src.read(length)
                    if len(body) == length:
                        record, interval = inspect_record(header, body, len(records), path, offset)
                        records.append(record)
                        if interval:
                            intervals[interval.source].append(interval)
                        offset += HEADER.size + length
                        continue
                    reason = 'truncated_body'
            problems.append(dict(file=str(path), offset=offset, reason=reason))
            break


def analyze_source(sid, arrival, tolerance):
    events = []
    def event(kind, left, right, **details):
        events.append(dict(kind=kind, source=sid, left=left.index, right=right.index, **details))
    for prev, cur in zip(arrival, arrival[1:]):
        if cur.start < prev.start:
            event('out_of_order', prev, cur)
    ordered = sorted(arrival, key=lambda it: (it.start, -it.end, it.index))
    first = previous = frontier = ordered[0]
    covered = first.end - first.start
    digests = {first.digest: first}
    for cur in ordered[1:]:
        delta = cur.start - frontier.end
        if cur.digest in digests:
            event('duplicate', digests[cur.digest], cur, duration_ns=str(cur.end - cur.start))
            continue
        digests[cur.digest] = cur
        if previous.period != cur.period:
            event('rate_change', previous, cur, old_period_ns=str(previous.period), new_period_ns=str(cur.period))
        previous = cur
        if delta:
            if delta > 0:
                begin, stop = frontier.end, cur.start
                signed = stop - begin
                kind = 'gap'
            else:
                begin, stop = cur.start, min(frontier.end, cur.end)
                signed = begin - stop
                kind = 'overlap'
            if abs(signed) <= tolerance:
                kind = 'within_tolerance'
            event(kind, frontier, cur, start_utc=utc_label(begin), end_utc=utc_label(stop),
                  duration_ns=str(abs(signed)), signed_delta_ns=str(signed))
        if cur.end > frontier.end:
            covered += cur.end - max(cur.start, frontier.end)
            frontier = cur
    span = frontier.end - first.start
    summary = dict(source=sid, trusted_records=len(ordered), first_utc=utc_label(first.start),
                   end_exclusive_utc=utc_label(frontier.end), span_ns=str(span),
                   covered_ns=str(covered), uncovered_in_span_ns=str(span - covered))
    return summary, events


def audit(paths, tolerance_ns=1000, window=None, expected_sources=()):
    if tolerance_ns < 0:
        raise ValueError('tolerance_ns must be nonnegative')
    records, intervals, problems = [], defaultdict(list), []
    for path in paths:
        try:
            scan_file(Path(path), records, intervals, problems)
        except OSError as error:
            problems.append(dict(file=str(path), reason='read_failure', detail=str(error)))
    sources, events = [], []
    for sid, arrival in sorted(intervals.items()):
        summary, found = analyze_source(sid, arrival, tolerance_ns)
        sources.append(summary)
        events.extend(found)
    report = dict(schema='seamseed/1', tolerance_ns=tolerance_ns, coverage='trusted record headers, half-open',
                records=records, sources=sources, events=events, file_problems=problems,
                event_counts=dict(sorted(Counter(e['kind'] for e in events).items())))
    if window is not None:
        report['window'] = window_ledger(window, expected_sources, records, intervals)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', nargs='+', metavar='FILE')
    parser.add_argument('--tolerance-ns', type=int, default=1000, help='label smaller or equal deviations within_tolerance (default 1000)')
    parser.add_argument('--window', nargs=2, metavar=('START_UTC', 'END_UTC'),
                        help='daily slices of a half-open window; date-only endpoints mean UTC midnight')
    parser.add_argument('--expect-source', action='append', default=[], metavar='SID',
                        help='also report this source even when absent (repeatable, requires --window)')
    parser.add_argument('--format', choices=('text', 'json', 'daily-csv', 'gap-csv'), default='text')
    args = parser.parse_args()
    if args.tolerance_ns < 0:
        parser.error('--tolerance-ns must be nonnegative')
    if (args.expect_source or args.format.endswith('-csv')) and not args.window:
        parser.error('--expect-source and CSV exports require --window START_UTC END_UTC')
    if any(not sid or any(not 33 <= ord(c) < 127 for c in sid) for sid in args.expect_source):
        parser.error('--expect-source requires a nonempty printable ASCII identifier')
    window = None
    if args.window:
        try:
            window = tuple(parse_endpoint(t) for t in args.window)
            if window[1] <= window[0]:
                raise ValueError('window end must follow window start')
        except (ValueError, OverflowError) as error:
            parser.error(str(error))
    report = audit(args.inputs, args.tolerance_ns, window, args.expect_source)
    records = report['records']
    if args.format == 'json':
        print(json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False))
    elif args.format.endswith('-csv'):
        write_csv(report['window'], args.format, sys.stdout)
        for issue in report['file_problems']:
            print(f"input problem: {issue}", file=sys.stderr)
        for record in records:
            if record['issues']:
                print(f"excluded {record['file']}@{record['offset']} {','.join(record['issues'])}", file=sys.stderr)
    else:
        print(f"{len(records)} records | {len(report['sources'])} trusted sources | tolerance {args.tolerance_ns} ns")
        for s in report['sources']:
            print(f"{s['source']}  {s['trusted_records']} records  {s['first_utc']} .. {s['end_exclusive_utc']}  uncovered={s['uncovered_in_span_ns']} ns")
        for e in report['events']:
            a, b = (records[e[k]] for k in ('left', 'right'))
            details = ' '.join(f'{k}={v}' for k, v in e.items() if k not in ('source', 'kind', 'left', 'right'))
            print(f"{e['kind']} {e['source']} {a['file']}@{a['offset']} -> {b['file']}@{b['offset']} {details}")
        for r in records:
            if r['issues']:
                print(f"excluded {r['file']}@{r['offset']} {','.join(r['issues'])} crc={r['crc_stored']}/{r['crc_computed']}")
        for p in report['file_problems']:
            print(f"input problem: {p}")
        if window:
            print('UTC daily coverage within requested window')
            for day in report['window']['days']:
                print(f"{day['source']} {day['utc_date']} {day['start_utc']} .. {day['end_exclusive_utc']}"
                      f" covered={day['covered_ns']} uncovered={day['uncovered_ns']} ns")
    return int(bool(report['file_problems'] or any(r['issues'] for r in records)))


if __name__ == '__main__':
    sys.exit(main())
