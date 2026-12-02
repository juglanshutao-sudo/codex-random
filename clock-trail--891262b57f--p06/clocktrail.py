"""Offline camera clock calibration and GPX attribution. Python 3.10+."""
import argparse
from bisect import bisect_left
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET


EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
SECOND = 1_000_000
ISO = r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d{1,6})?'
ZONE = r'(?:Z|[+-]\d\d:\d\d)'
COLUMNS = ('camera session file local status corrected_utc clock_mode offset_s '
           'drift_ppm clock_bound_s utc_remainder_us failed_checks candidates segment left_utc right_utc gap_s '
           'latitude longitude').split()


def timestamp(value, zone=None):
    if zone is not None:
        if not re.fullmatch(ISO, value) or not re.fullmatch(ZONE, zone):
            raise ValueError(f'invalid local timestamp or fixed offset: {value!r} {zone!r}')
        value += zone
    if not re.fullmatch(ISO + ZONE, value):
        raise ValueError(f'timestamp requires date, seconds and UTC offset: {value!r}')
    if value[-1] != 'Z' and (int(value[-5:-3]) > 23 or int(value[-2:]) > 59):
        raise ValueError(f'invalid UTC offset in {value!r}')
    delta = datetime.fromisoformat(value.replace('Z', '+00:00')) - EPOCH
    return (delta.days * 86400 + delta.seconds) * SECOND + delta.microseconds


def fmt_time(micros):
    return (EPOCH + timedelta(microseconds=round(micros))).isoformat().replace('+00:00', 'Z')


def number(value, label):
    n = float(value)
    if not math.isfinite(n) or n < 0:
        raise ValueError(f'{label} must be finite and nonnegative')
    return n


def read_table(data, columns, name, extra_fields=None):
    reader = csv.DictReader(StringIO(data.decode('utf-8-sig'), newline=''), strict=True)
    fields = reader.fieldnames or []
    if any(not name.strip() for name in fields) or len(fields) != len(set(fields)) or not set(columns) <= set(fields):
        raise ValueError(f'{name}: required unique columns: {", ".join(columns)}')
    if extra_fields is not None:
        extra_fields.extend(k for k in fields if k not in columns)
    rows = []
    for row in reader:
        if None in row or None in row.values() or any(not row[k].strip() for k in columns):
            raise ValueError(f'{name}: missing or surplus value at line {reader.line_num}')
        rows.append({k: v.strip() if k in columns else v for k,v in row.items()})
    return rows


@dataclass(frozen=True)
class Anchor:
    cam: int
    utc: int
    bound: Fraction
    metadata: dict


@dataclass
class Clock:
    zone: str
    anchors: list
    ticks: list

    def predict(self, local, max_age, ppm):
        t = timestamp(local, self.zone)
        i = bisect_left(self.ticks, t)
        if i < len(self.ticks) and t == self.ticks[i]:
            a = self.anchors[i]
            return a.utc, a.bound, 'anchor', (a.utc-t)/SECOND, None
        if len(self.anchors) == 1:
            a = self.anchors[0]
            age = Fraction(abs(t-a.cam), SECOND)
            if age > max_age:
                return None
            return t+a.utc-a.cam, a.bound+age*Fraction(str(ppm))/SECOND, 'single_offset', (a.utc-a.cam)/SECOND, None
        if i == 0 or i == len(self.ticks):
            return None
        a, b = self.anchors[i-1:i+1]
        f = Fraction(t-a.cam, b.cam-a.cam)
        delta = f * (b.utc-a.utc)
        utc = a.utc + delta
        drift = ((b.utc-a.utc) - (b.cam-a.cam))/(b.cam-a.cam)*1e6
        return utc, (1-f)*a.bound+f*b.bound, 'bracket', float((utc-t)/SECOND), drift


def clocks(data):
    grouped = defaultdict(list)
    zones = {}
    fields = ['camera','session','local','zone','utc','bound_s']
    for r in read_table(data, fields, 'anchors'):
        key = r['camera'], r['session']
        if key in zones and zones[key] != r['zone']:
            raise ValueError(f'{key}: fixed offset changed within session')
        zones[key] = r['zone']
        number(r['bound_s'], 'anchor error')
        grouped[key].append(Anchor(timestamp(r['local'], r['zone']), timestamp(r['utc']),
                                   Fraction(r['bound_s']), {k:v for k,v in r.items() if k not in fields}))
    result = {}
    for key, anchors in grouped.items():
        anchors.sort(key=lambda a: a.cam)
        if any(b.cam <= a.cam or b.utc <= a.utc for a,b in zip(anchors, anchors[1:])):
            raise ValueError(f'{key}: duplicated camera time or nonmonotone UTC anchors')
        result[key] = Clock(zones[key], anchors, [a.cam for a in anchors])
    return result


@dataclass(frozen=True)
class Fix:
    time: int
    lat: float
    lon: float


@dataclass
class Run:
    label: str
    name: str
    points: list
    times: list

    def position(self, t):
        i = bisect_left(self.times, t)
        b = self.points[i]
        if t == b.time:
            return b, b, b.lat, b.lon
        a = self.points[i-1]
        f = float((t-a.time)/(b.time-a.time))
        angle = (b.lon-a.lon+180)%360-180
        if abs(angle) == 180:
            return a,b,None,None
        return a,b,a.lat+f*(b.lat-a.lat),(a.lon+f*angle+180)%360-180


def read_gpx(data, source, max_gap):
    root = ET.fromstring(data)
    namespace = root.tag.split('}')[0]+'}' if '}' in root.tag else ''
    if root.tag != namespace+'gpx':
        raise ValueError(f'{source}: expected GPX root')
    runs, breaks = [], Counter()
    for it, track in enumerate(root.findall(namespace+'trk'), 1):
        name = track.findtext(namespace+'name') or ''
        for iseg, segment in enumerate(track.findall(namespace+'trkseg'), 1):
            groups, points = [], []
            for idx, p in enumerate(segment.findall(namespace+'trkpt'), 1):
                value = p.findtext(namespace+'time')
                if not value or p.findtext(namespace+'fix') == 'none':
                    breaks['untimed_or_no_fix'] += 1
                    if points:
                        groups.append(points)
                        points = []
                    continue
                t = timestamp(value.strip())
                try:
                    lat, lon = float(p.attrib['lat']), float(p.attrib['lon'])
                except (ValueError, KeyError) as exc:
                    raise ValueError(f'{source}/{it}/{iseg}/{idx}: missing or invalid coordinate') from exc
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError(f'{source}/{it}/{iseg}/{idx}: coordinate outside range')
                if points and t <= points[-1].time:
                    raise ValueError(f'{source}/{it}/{iseg}/{idx}: timestamps must increase')
                if points and t-points[-1].time > max_gap*SECOND:
                    breaks['max_gap'] += 1
                    groups.append(points)
                    points = []
                points.append(Fix(t, lat, lon))
            if points:
                groups.append(points)
            for part, fixes in enumerate(groups, 1):
                label = f'{source}/t{it}/s{iseg}/r{part}'
                runs.append(Run(label,name,fixes,[p.time for p in fixes]))
    return runs, breaks


def clock_span(clock, t):
    """A failed check blocks the open fitted interval that predicted it."""
    if len(clock.ticks) == 1:
        return ('single', 0)
    i = bisect_left(clock.ticks, t)
    if i < len(clock.ticks) and t == clock.ticks[i]:
        return ('anchor', i)
    return ('interval', i)


def assess_checks(data, models, max_age, ppm):
    fields = ['check_id','camera','session','local','utc','bound_s']
    checks, blocked, seen_ids, seen_ticks = [], defaultdict(list), set(), set()
    for row in read_table(data, fields, 'clock checks'):
        key = (row['camera'], row['session'])
        model = models.get(key)
        t = timestamp(row['local'], model.zone if model else 'Z')
        reference = timestamp(row['utc'])
        number(row['bound_s'], 'check error')
        reference_bound = Fraction(row['bound_s'])
        if row['check_id'] in seen_ids or (key, t) in seen_ticks:
            raise ValueError('duplicate clock check ID or session timestamp')
        seen_ids.add(row['check_id'])
        seen_ticks.add((key,t))
        if model and t in model.ticks:
            raise ValueError(f'check {row["check_id"]} repeats a fitted anchor')
        entry = dict(row, state='no_clock')
        checks.append(entry)
        if not model:
            continue
        pred = model.predict(row['local'], max_age, ppm)
        if pred is None:
            entry['state'] = 'outside_clock_support'
            continue
        predicted, bound, mode, _, _ = pred
        residual = Fraction(predicted - reference, SECOND)
        allowed = bound + reference_bound
        span = clock_span(model, t)
        entry.update(predicted_utc=fmt_time(predicted), utc_remainder_us=str(predicted-round(predicted)),
                     mode=mode, residual_s=float(residual), combined_bound_s=float(allowed),
                     state='consistent' if abs(residual) <= allowed else 'contradicted')
        if span[0] == 'interval':
            entry['interval_nominal_utc'] = [fmt_time(model.ticks[i]) for i in (span[1]-1,span[1])]
        if entry['state'] == 'contradicted':
            blocked[(key,span)].append(row['check_id'])
    return checks, blocked


def correlate(row, clock, runs, max_age, ppm, blocked=None):
    row = dict(row)
    if not re.fullmatch(ISO, row['local']):
        raise ValueError(f'invalid photo timestamp: {row["local"]!r}')
    timestamp(row['local'], 'Z')  # Validate calendar dates even for unknown cameras.
    if not clock:
        return dict(row, status='no_clock')
    prediction = clock.predict(row['local'], max_age, ppm)
    if prediction is None:
        return dict(row, status='outside_clock_support')
    t, bound, mode, offset, drift = prediction
    margin = math.ceil(bound*SECOND)
    row.update(corrected_utc=fmt_time(t), utc_remainder_us=str(t-round(t)), clock_mode=mode, offset_s=round(offset,6),
               drift_ppm='' if drift is None else round(drift,6), clock_bound_s=margin/SECOND)
    if blocked:
        span = clock_span(clock, timestamp(row['local'], clock.zone))
        failures = blocked.get(((row['camera'],row['session']),span))
        if failures and mode != 'anchor':
            return dict(row,status='clock_contradicted', failed_checks=json.dumps(failures,ensure_ascii=False))
    hits = [r for r in runs if r.times[0] <= t+margin and t-margin <= r.times[-1]]
    row['candidates'] = '|'.join(r.label for r in hits)
    if not hits:
        return dict(row, status='no_track_support')
    if len(hits) > 1:
        return dict(row, status='multiple_tracks')
    r = hits[0]
    if t-margin < r.times[0] or t+margin > r.times[-1]:
        return dict(row, status='clock_window_crosses_edge')
    a,b,lat,lon = r.position(t)
    row.update(segment=r.label, left_utc=fmt_time(a.time), right_utc=fmt_time(b.time),
               gap_s=(b.time-a.time)/SECOND)
    if lat is None:
        return dict(row, status='ambiguous_longitude')
    return dict(row, status='located', latitude=round(lat,8), longitude=round(lon,8))


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def batch(args):
    out = args.out
    if out.exists() or out.is_symlink():
        raise ValueError(f'output already exists: {out}; choose a new directory')
    inputs = {}
    def load(role, path):
        data = path.read_bytes()
        inputs[role] = {'basename':path.name, 'sha256':sha256(data).hexdigest()}
        return data
    extra_names = []
    photos = read_table(load('photos', args.photos), ['camera','session','file','local'], 'photos', extra_names)
    occupied = set(COLUMNS) | set(extra_names)
    extra_columns = {}
    for key in extra_names:
        name = key
        if name in COLUMNS:
            name = 'photo.' + name
            while name in occupied:
                name = 'photo.' + name
        extra_columns[key] = name
        occupied.add(name)
    photos = [{extra_columns.get(k,k):v for k,v in row.items()} for row in photos]
    keys = {(r['camera'],r['session'],r['file']) for r in photos}
    if len(keys) != len(photos):
        raise ValueError('duplicate photo identifier within a session')
    models = clocks(load('anchors', args.anchors))
    runs, breaks = [], Counter()
    for i, path in enumerate(args.gpx,1):
        src = 'gpx'+str(i)
        group, reasons = read_gpx(load(src, path), src, args.max_gap)
        runs.extend(group)
        breaks.update(reasons)
    if not runs:
        raise ValueError('tracks contain no timed valid fixes')
    checks, blocked = [], {}
    if args.clock_checks:
        checks, blocked = assess_checks(load('clock_checks',args.clock_checks), models,
                                        args.single_max_age, args.single_drift_ppm)
    rows = [correlate(r, models.get((r['camera'],r['session'])), runs,
                      args.single_max_age, args.single_drift_ppm, blocked) for r in photos]
    geo = []
    for r in rows:
        if r['status'] == 'located':
            geo.append(dict(type='Feature', geometry=dict(type='Point',coordinates=[r['longitude'],r['latitude']]),
                            properties={k:v for k,v in r.items() if k not in ('latitude','longitude')}))
    report = dict(schema=3, inputs=inputs, clock_checks=checks, photo_metadata_columns=extra_columns, photos=len(rows), located=len(geo),
                  status_counts=dict(Counter(r['status'] for r in rows)), split_counts=dict(breaks),
                  settings=dict(max_gap_s=args.max_gap, single_max_age_s=args.single_max_age,
                                single_drift_ppm=args.single_drift_ppm),
                  uncertainty='Conditional clock-time bounds only. No spatial accuracy estimate.',
                  clocks=[dict(camera=k[0],session=k[1],zone=c.zone,
                               anchors=[dict(nominal_utc=fmt_time(a.cam),reference_utc=fmt_time(a.utc),
                                             bound_s=float(a.bound), metadata=a.metadata) for a in c.anchors])
                          for k,c in sorted(models.items())],
                  segments=[dict(id=r.label,name=r.name,points=len(r.points),start=fmt_time(r.times[0]),
                                 end=fmt_time(r.times[-1])) for r in runs])
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix='.clocktrail-') as tmp:
        ready = Path(tmp)/'batch'
        ready.mkdir()
        with (ready/'review.csv').open('w',encoding='utf-8',newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=COLUMNS + list(extra_columns.values()))
            writer.writeheader()
            writer.writerows(rows)
        write_json(ready/'positions.geojson',dict(type='FeatureCollection', features=geo))
        write_json(ready/'quality.json',report)
        ready.rename(out)
    print(f'{len(geo)}/{len(rows)} located. Review: {out}/review.csv')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('photos','anchors','out'):
        ap.add_argument('--'+name, type=Path, required=True)
    ap.add_argument('--clock-checks',type=Path,help='held-out reference-clock observations CSV')
    ap.add_argument('--gpx',type=Path,action='append',required=True)
    ap.add_argument('--max-gap',type=float,default=60,help='longest connected GPX interval (seconds)')
    ap.add_argument('--single-max-age',type=float,default=21600,help='one-anchor horizon (seconds)')
    ap.add_argument('--single-drift-ppm',type=float,default=100,help='assumed one-anchor drift bound (ppm)')
    args = ap.parse_args()
    try:
        for label in ('max_gap','single_max_age','single_drift_ppm'):
            number(getattr(args,label),label)
        batch(args)
    except (OSError, ValueError, OverflowError, csv.Error, ET.ParseError) as exc:
        ap.exit(2,f'input/output error: {exc}\n')


if __name__ == '__main__':
    main()
