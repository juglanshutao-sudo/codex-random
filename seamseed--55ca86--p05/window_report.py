"""UTC daily coverage ledger for an explicitly requested, half-open interval."""
from bisect import bisect_right
from collections import defaultdict
import csv
from datetime import date, timedelta
from fractions import Fraction
import re

from clock_axis import utc_label, utc_start

UTC_LABEL = re.compile(r'(\d{4}-\d\d-\d\d)(?:T(\d\d):(\d\d):(\d\d)(?:\.(\d{1,9}))?Z)?', re.ASCII)


def parse_endpoint(text):
    match = UTC_LABEL.fullmatch(text)
    if not match:
        raise ValueError(f'invalid UTC endpoint {text!r}; expected YYYY-MM-DD or YYYY-MM-DDThh:mm:ss[.ns]Z')
    day, hour, minute, second, fraction = match.groups()
    day = date.fromisoformat(day)
    return utc_start(day.year, day.timetuple().tm_yday, int(hour or 0), int(minute or 0),
                     int(second or 0), int((fraction or '').ljust(9, '0')))


def day_slices(start, end):
    if end <= start:
        raise ValueError('window end must follow window start')
    day = date.fromisoformat(utc_label(start)[:10])
    left = start
    while left < end:
        if day == date.max:
            yield day.isoformat(), left, end
            break
        tomorrow = day + timedelta(days=1)
        midnight = utc_start(tomorrow.year, tomorrow.timetuple().tm_yday, 0, 0, 0, 0)
        yield day.isoformat(), left, min(midnight, end)
        day, left = tomorrow, midnight


def piece(begin, end, origin):
    return dict(start_utc=utc_label(begin), end_exclusive_utc=utc_label(end),
                start_offset_ns=str(begin - origin), end_offset_ns=str(end - origin),
                duration_ns=str(end - begin))


def one_day(source, day, left, right, rows, records):
    def witness(index):
        r = records[index]
        return dict(record_index=index, file=r['file'], offset=r['offset'])

    merged = []
    for row in rows:
        start, stop = max(row.start, left), min(row.end, right)
        if merged and start <= merged[-1][1]:
            if stop > merged[-1][1]:
                merged[-1][1] = stop
                merged[-1][3] = row.index
        else:
            merged.append([start, stop, row.index, row.index])

    intervals, gaps = [], []
    cursor, last = left, None
    covered = Fraction(0)
    for start, stop, first_idx, last_idx in merged:
        first, final = witness(first_idx), witness(last_idx)
        if start > cursor:
            gap = piece(cursor, start, left)
            gaps.append(dict(**gap, kind='leading' if last is None else 'interior',
                             left_record=last, right_record=first))
        intervals.append(dict(**piece(start, stop, left), start_record=first, end_record=final))
        covered += stop - start
        cursor, last = stop, final
    if cursor < right:
        gaps.append(dict(**piece(cursor, right, left), kind='whole_slice' if last is None else 'trailing',
                         left_record=last, right_record=None))
    duration = right - left
    return dict(source=source, utc_date=day, start_utc=utc_label(left), end_exclusive_utc=utc_label(right),
                duration_ns=str(duration), covered_ns=str(covered), uncovered_ns=str(duration - covered),
                coverage_fraction=str(covered / duration), intersecting_records=len(rows),
                covered_intervals=intervals, uncovered_intervals=gaps)


def window_ledger(window, expected, records, intervals):
    start, end = window
    slices = list(day_slices(start, end))
    day_ends = [right for _, _, right in slices]
    # CRC-confirmed source names can include valid header-only or excluded short records.
    known = {r['source'] for r in records if r['source'] and r['crc_stored'] == r['crc_computed']}
    daily = []
    for sid in sorted(known | set(expected)):
        buckets = defaultdict(list)
        for row in sorted(intervals.get(sid, ()), key=lambda r: (r.start, -r.end, r.index)):
            i = bisect_right(day_ends, row.start)
            while i < len(slices) and slices[i][1] < row.end:
                buckets[i].append(row)
                i += 1
        for i, (day, left, right) in enumerate(slices):
            daily.append(one_day(sid, day, left, right, buckets[i], records))
    return dict(start_utc=utc_label(start), end_exclusive_utc=utc_label(end),
                duration_ns=str(end - start), expected_sources=sorted(set(expected)), days=daily)


def write_csv(ledger, mode, destination):
    if mode == 'daily-csv':
        columns = ['source', 'utc_date', 'start_utc', 'end_exclusive_utc', 'duration_ns', 'covered_ns',
                   'uncovered_ns', 'coverage_fraction', 'intersecting_records', 'uncovered_interval_count']
        writer = csv.DictWriter(destination, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        for day in ledger['days']:
            writer.writerow(dict(day, uncovered_interval_count=len(day['uncovered_intervals'])))
    else:
        columns = ['source', 'utc_date', 'kind', 'start_utc', 'end_exclusive_utc', 'start_offset_ns',
                   'end_offset_ns', 'duration_ns', 'left_file', 'left_offset', 'right_file', 'right_offset']
        writer = csv.DictWriter(destination, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        for day in ledger['days']:
            for gap in day['uncovered_intervals']:
                row = dict(gap, source=day['source'], utc_date=day['utc_date'])
                for side in ('left', 'right'):
                    ref = gap[side + '_record']
                    if ref is not None:
                        row[side + '_file'] = ref['file']
                        row[side + '_offset'] = ref['offset']
                writer.writerow(row)
