"""Offline edition comparison for tabulated station ratings."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

from handoff import Coverage, impact_report

DATES = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)')
TIMELINE = 'station edition rating from_utc until_utc table form stage_unit flow_unit datum'.split()
OBSERVATIONS = 'station time stage stage_unit datum'.split()
METHOD = 'expanded_adjacent_linear'
SIDES = ('old', 'new')
SIDE_FIELDS = 'rating form status q h_lo q_lo h_hi q_hi domain_min domain_max outside_direction timeline_row table'.split()
DETAIL = ['station', 'time_utc', 'stage', 'stage_unit', 'flow_unit', 'datum', 'method']
DETAIL += [f'{side}_{k}' for side in SIDES for k in SIDE_FIELDS]
DETAIL += ['source_row', 'period', 'grid_position', 'comparison', 'delta_q', 'delta_pct', 'pct_status']
RUN_FIELDS = 'station first_utc last_utc samples old_rating new_rating peak_time_utc peak_delta_q peak_magnitude_q flow_unit method'.split()


def instant(value):
    if not DATES.fullmatch(value):
        raise ValueError('use a timestamp with seconds and time zone')
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError(f'invalid timestamp {value}') from exc


def stamp(t):
    return t.isoformat().replace('+00:00', 'Z')


def number(value):
    if len(value) > 40 or not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)', value, re.ASCII):
        raise ValueError(f'invalid decimal {value!r}')
    return Fraction(Decimal(value))


def display(value):
    if value is None:
        return ''
    with localcontext() as ctx:
        ctx.prec = 50
        return format((Decimal(value.numerator) / Decimal(value.denominator)).normalize(), 'f')


def read_csv(path, fields):
    data = path.read_bytes()
    reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig'), newline=''), strict=True)
    if sorted(reader.fieldnames or []) != sorted(fields):
        raise ValueError(f'{path.name}: expected columns {", ".join(fields)}')
    rows = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f'{path.name}:{reader.line_num}: wrong field count')
        rows.append((reader.line_num, {k: v.strip() for k, v in row.items()}))
    return rows, hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Curve:
    heights: tuple
    flows: tuple
    digest: str

    def evaluate(self, height):
        index = bisect_left(self.heights, height)
        if index < len(self.heights) and self.heights[index] == height:
            return 'grid', self.flows[index], index, index
        if index == 0 or index == len(self.heights):
            return 'outside', None, None, None
        lo = index - 1
        fraction = (height - self.heights[lo]) / (self.heights[index] - self.heights[lo])
        flow = self.flows[lo] + fraction * (self.flows[index] - self.flows[lo])
        return 'linear', flow, lo, index


def load_curve(path):
    rows, digest = read_csv(path, ['stage', 'flow'])
    heights, flows = [], []
    for line, row in rows:
        try:
            h, q = number(row['stage']), number(row['flow'])
            if heights and h <= heights[-1]:
                raise ValueError('stages must strictly increase')
            heights.append(h)
            flows.append(q)
        except ValueError as exc:
            raise ValueError(f'{path.name}:{line}: {exc}') from exc
    if len(heights) < 2:
        raise ValueError(f'{path.name}: need two or more expanded rows')
    return Curve(tuple(heights), tuple(flows), digest)


@dataclass(frozen=True)
class Period:
    begin: datetime
    end: datetime
    rating: str
    form: str
    curve: Curve
    line: int
    table: str


@dataclass
class Schedule:
    periods: list
    starts: list

    def active(self, t):
        i = bisect_right(self.starts, t) - 1
        if i >= 0 and t < self.periods[i].end:
            return self.periods[i]
        return None


def schedules(path, station):
    rows, digest = read_csv(path, TIMELINE)
    by_side = {side: [] for side in SIDES}
    curves, signatures = {}, {}
    settings = None
    for line, row in rows:
        if row['station'] != station:
            continue
        try:
            if not all(row.values()):
                raise ValueError('empty timeline field')
            side, rating, form = row['edition'], row['rating'], row['form']
            if side not in SIDES or form not in ('expanded_base', 'expanded_shift_adjusted'):
                raise ValueError('invalid edition or expanded table form')
            units = (row['stage_unit'], row['flow_unit'], row['datum'])
            if units[0] not in ('ft', 'm') or units[1] not in ('ft3/s', 'm3/s'):
                raise ValueError('unsupported units')
            if settings is not None and units != settings:
                raise ValueError('station rating units/datum mismatch')
            settings = units
            begin, end = instant(row['from_utc']), instant(row['until_utc'])
            if begin >= end:
                raise ValueError('empty or reversed effective period')
            table = row['table']
            if Path(table).is_absolute() or '..' in Path(table).parts:
                raise ValueError('table path must be relative to the timeline directory')
            if table not in curves:
                curves[table] = load_curve(path.parent / table)
            curve = curves[table]
            identity = (form, curve.heights, curve.flows)
            if rating in signatures and signatures[rating] != identity:
                raise ValueError(f'{rating}: a rating ID names different tables')
            signatures[rating] = identity
            by_side[side].append(Period(begin, end, rating, form, curve, line, table))
        except ValueError as exc:
            raise ValueError(f'{path.name}:{line}: {exc}') from exc
    timelines = {}
    for side, periods in by_side.items():
        if not periods:
            raise ValueError(f'{station}: no {side} edition in timeline')
        periods.sort(key=lambda p: p.begin)
        for left, right in zip(periods, periods[1:]):
            if right.begin < left.end:
                raise ValueError(f'{station}/{side}: overlapping periods at {stamp(right.begin)}')
        timelines[side] = Schedule(periods, [p.begin for p in periods])
    return timelines, settings, digest, {name: c.digest for name, c in curves.items()}


def observations(path, station, settings, begin, end):
    rows, digest = read_csv(path, OBSERVATIONS)
    selected = {}
    station_in_file = False
    for line, row in rows:
        if row['station'] != station:
            continue
        try:
            station_in_file = True
            t = instant(row['time'])
            if (begin and t < begin) or (end and t >= end):
                continue
            if t in selected:
                raise ValueError(f'duplicate sample at {stamp(t)}')
            if (row['stage_unit'], row['datum']) != (settings[0], settings[2]):
                raise ValueError('observation units/datum differ from rating')
            selected[t] = (number(row['stage']) if row['stage'] else None, line)
        except ValueError as exc:
            raise ValueError(f'{path.name}:{line}: {exc}') from exc
    if not selected and not (station_in_file and begin and end):
        raise ValueError(f'{station}: no observations in selection')
    return [(t, *selected[t]) for t in sorted(selected)], digest


def evaluate(period, height):
    result = {k: '' for k in SIDE_FIELDS}
    if not period:
        result['status'] = 'no_rating'
        return result, None
    result.update(rating=period.rating, form=period.form, timeline_row=period.line, table=period.table)
    curve = period.curve
    result.update(domain_min=display(curve.heights[0]), domain_max=display(curve.heights[-1]))
    if height is None:
        result['status'] = 'missing_stage'
        return result, None
    status, q, lo, hi = curve.evaluate(height)
    result['status'] = status
    if status == 'outside':
        result['outside_direction'] = 'below' if height < curve.heights[0] else 'above'
    if q is not None:
        result.update(q=display(q), h_lo=display(curve.heights[lo]), q_lo=display(curve.flows[lo]),
                      h_hi=display(curve.heights[hi]), q_hi=display(curve.flows[hi]))
    return result, q


def compare(station, t, height, timelines, settings):
    stage_unit, flow_unit, datum = settings
    row = dict(station=station, time_utc=stamp(t), stage=display(height), stage_unit=stage_unit,
               flow_unit=flow_unit, datum=datum, method=METHOD)
    qs = []
    for side in SIDES:
        attrs, q = evaluate(timelines[side].active(t), height)
        row.update({f'{side}_{k}': v for k, v in attrs.items()})
        qs.append(q)
    old, new = qs
    delta = None if None in qs else new - old
    pct = None if delta is None or old == 0 else 100 * delta / old
    status = 'unavailable' if delta is None else 'changed' if delta else 'same'
    row.update(comparison=status, delta_q=display(delta), delta_pct=display(pct),
               pct_status='unavailable' if delta is None else 'zero_base' if old == 0 else 'ok')
    return row, delta


def run(args):
    if args.cadence_minutes <= 0:
        raise ValueError('cadence must be positive')
    if args.out.exists():
        raise ValueError('output path already exists; choose a new directory')
    if not args.out.parent.is_dir():
        raise ValueError('output parent directory must exist')
    begin = instant(args.start) if args.start else None
    end = instant(args.until) if args.until else None
    if begin and end and end <= begin:
        raise ValueError('empty or reversed selection window')
    timelines, settings, timeline_hash, hashes = schedules(args.timeline, args.station)
    samples, observation_hash = observations(args.observations, args.station, settings, begin, end)
    coverage = Coverage(timelines, samples, begin, end, args.cadence_minutes)
    recorded = stamp(instant(args.recorded_at)) if args.recorded_at else None
    context = dict(case_id=args.case_id, reason=args.reason, recorded_at_utc=recorded)
    tmp = Path(tempfile.mkdtemp(prefix='.gauge-', dir=args.out.parent))
    try:
        counts = Counter()
        overall_peak = None
        segments = []
        previous_time = None
        previous_periods = None
        peak_magnitude = None
        with (tmp / 'samples.csv').open('w', newline='', encoding='utf-8') as src:
            writer = csv.DictWriter(src, DETAIL)
            writer.writeheader()
            for t, height, source_line in samples:
                row, delta = compare(args.station, t, height, timelines, settings)
                row['source_row'] = source_line
                row['period'], row['grid_position'] = coverage.add(t, row)
                writer.writerow(row)
                counts[row['comparison']] += 1
                if not delta:
                    previous_time = None
                    continue
                periods = tuple(timelines[s].active(t) for s in SIDES)
                contiguous = (previous_time is not None and periods == previous_periods
                              and (t - previous_time).total_seconds() == args.cadence_minutes * 60)
                if not contiguous:
                    segments.append(dict(station=args.station, first_utc=stamp(t), samples=0,
                                         old_rating=row['old_rating'], new_rating=row['new_rating'],
                                         flow_unit=settings[1], method=METHOD))
                    peak_magnitude = None
                segment = segments[-1]
                segment.update(last_utc=stamp(t), samples=segment['samples'] + 1)
                if peak_magnitude is None or abs(delta) > peak_magnitude:
                    segment.update(peak_time_utc=stamp(t), peak_delta_q=display(delta), peak_magnitude_q=display(abs(delta)))
                    peak_magnitude = abs(delta)
                if overall_peak is None or abs(delta) > overall_peak[0]:
                    overall_peak = (abs(delta), stamp(t), display(delta))
                previous_time, previous_periods = t, periods
        with (tmp / 'affected.csv').open('w', newline='', encoding='utf-8') as src:
            writer = csv.DictWriter(src, RUN_FIELDS)
            writer.writeheader()
            writer.writerows(segments)
        periods, gaps, balance = coverage.finish(tmp)
        summary = dict(review_context=context, coverage=balance, station=args.station, start_utc=stamp(begin) if begin else None,
                       until_utc=stamp(end) if end else None, cadence_minutes=args.cadence_minutes,
                       samples=len(samples), changed=counts['changed'], same=counts['same'],
                       unavailable=counts['unavailable'], affected_runs=len(segments), method=METHOD,
                       stage_unit=settings[0], flow_unit=settings[1], datum=settings[2],
                       peak_change=dict(time_utc=overall_peak[1], delta_q=overall_peak[2],
                                        magnitude_q=display(overall_peak[0])) if overall_peak else None,
                       sha256=dict(timeline=timeline_hash, observations=observation_hash, tables=hashes))
        (tmp / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        impact_report(tmp / 'impact.md', summary, periods, gaps, segments)
        tmp.rename(args.out)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    print(f"{args.station} | {len(samples)} samples | {counts['changed']} changed | "
          f"{len(segments)} affected runs | {counts['unavailable']} unavailable")
    if overall_peak:
        print(f"Peak magnitude {display(overall_peak[0])} {settings[1]} at {overall_peak[1]} | "
              f"signed change (new minus old) {overall_peak[2]} {settings[1]}")
    print(args.out)


def main():
    parser = argparse.ArgumentParser(description='Compare two historical expanded rating schedules.')
    parser.add_argument('--station', required=True, help='station ID, including leading zeros')
    parser.add_argument('--timeline', required=True, type=Path, help='edition schedule CSV')
    parser.add_argument('--observations', required=True, type=Path, help='measured stage CSV')
    parser.add_argument('--start', help='inclusive ISO timestamp with offset')
    parser.add_argument('--until', help='exclusive ISO timestamp with offset')
    parser.add_argument('--cadence-minutes', required=True, type=int, help='expected sample spacing')
    parser.add_argument('--case-id', help='review case identifier for the handoff report')
    parser.add_argument('--reason', help='review context or reason for changing the rating')
    parser.add_argument('--recorded-at', help='ISO timestamp of the supplied review record')
    parser.add_argument('--out', required=True, type=Path, help='new output directory')
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
