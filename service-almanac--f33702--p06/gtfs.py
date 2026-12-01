"""Read the GTFS tables needed to attribute route origins. No ZIP extraction."""
import csv
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from hashlib import file_digest
from io import TextIOWrapper
from pathlib import PurePosixPath
import re
from zipfile import ZipFile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from semantics import Window

WEEK = 'monday tuesday wednesday thursday friday saturday sunday'.split()
CLOCK = re.compile(r'([0-9]+):([0-5][0-9]):([0-5][0-9])')


def seconds(value):
    match = CLOCK.fullmatch(value)
    if not match:
        raise ValueError(f"invalid GTFS time {value!r}")
    h, m, s = map(int, match.groups())
    return h * 3600 + m * 60 + s


def datestamp(value):
    if not re.fullmatch(r'[0-9]{8}', value):
        raise ValueError(f"invalid GTFS date {value!r}")
    return date.fromisoformat(value)


def integer(value):
    if not re.fullmatch(r'[0-9]+', value):
        raise ValueError(f"expected a nonnegative integer, got {value!r}")
    return int(value)


@contextmanager
def at(name, n):
    try:
        yield
    except ValueError as exc:
        raise ValueError(f'{name}.txt line {n}: {exc}') from exc


def put(mapping, key, value):
    if not key or key in mapping:
        raise ValueError(f'empty or duplicate key {key!r}')
    mapping[key] = value


@dataclass
class Feed:
    digest: str
    zone: ZoneInfo
    agencies: list
    routes: dict
    rules: dict
    exceptions: dict
    origins: dict
    earliest: date
    latest: date
    max_time: int
    publication: tuple | None


def read_feed(path):
    with open(path, 'rb') as raw:
        digest = file_digest(raw, 'sha256').hexdigest()
        raw.seek(0)
        with ZipFile(raw) as archive:
            return _load(archive, digest)


def _load(archive, digest):
    tables = {}
    relevant = {'agency','routes','trips','stop_times','calendar','calendar_dates','frequencies','feed_info'}
    parents = set()
    for member in archive.infolist():
        p = PurePosixPath(member.filename)
        if member.is_dir() or '__MACOSX' in p.parts or p.suffix != '.txt' or p.stem not in relevant:
            continue
        put(tables, p.stem, member)
        parents.add(p.parent)
    if len(parents) != 1:
        raise ValueError('expected GTFS tables in one directory inside the ZIP')
    if not {'calendar','calendar_dates'} & tables.keys():
        raise ValueError('provide calendar.txt or calendar_dates.txt')

    def rows(name, fields, optional=False):
        if name not in tables:
            if optional:
                return
            raise ValueError(f'missing {name}.txt')
        with archive.open(tables[name]) as binary, TextIOWrapper(binary, encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream, strict=True)
            header = reader.fieldnames or []
            missing = set(fields) - set(header)
            if missing or len(header) != len(set(header)):
                raise ValueError(f'{name}.txt: missing or duplicate columns; required {", ".join(fields)}')
            for row in reader:
                if None in row or None in row.values():
                    raise ValueError(f'{name}.txt line {reader.line_num}: inconsistent column count')
                yield reader.line_num, row

    agencies = set()
    zones = set()
    for n, row in rows('agency', ['agency_name','agency_timezone']):
        agencies.add(row['agency_name'])
        zones.add(row['agency_timezone'])
    if len(zones) != 1:
        raise ValueError('agency.txt must specify one common agency timezone')
    try:
        zone = ZoneInfo(zones.pop())
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f'unknown agency_timezone or missing system tzdata: {exc}') from exc

    routes = {}
    for n, row in rows('routes', ['route_id']):
        with at('routes', n):
            name = ' · '.join(filter(None, (row.get('route_short_name'), row.get('route_long_name'))))
            put(routes, row['route_id'], name or row['route_id'])

    rules = {}
    exceptions = defaultdict(dict)
    bounds = []
    for n, row in rows('calendar', ['service_id','start_date','end_date',*WEEK], True):
        with at('calendar', n):
            start, end = (datestamp(row[k]) for k in ('start_date','end_date'))
            if end < start or any(row[k] not in ('0','1') for k in WEEK):
                raise ValueError('invalid date span or weekday flag')
            put(rules, row['service_id'], (start,end,tuple(int(row[k]) for k in WEEK)))
            bounds.extend((start,end))
    for n, row in rows('calendar_dates',['service_id','date','exception_type'],True):
        with at('calendar_dates', n):
            day = datestamp(row['date'])
            if row['exception_type'] not in ('1','2'):
                raise ValueError('exception_type must be 1 or 2')
            put(exceptions[day], row['service_id'], int(row['exception_type']))
            bounds.append(day)
    if not bounds:
        raise ValueError('no dates in calendar.txt/calendar_dates.txt')
    known_services = set(rules).union(*(r.keys() for r in exceptions.values()))
    trips = {}
    for n, row in rows('trips',['route_id','service_id','trip_id']):
        with at('trips', n):
            if row['route_id'] not in routes or row['service_id'] not in known_services:
                raise ValueError('unknown route_id or service_id: ' + repr((row['route_id'], row['service_id'])))
            put(trips, row['trip_id'], (row['route_id'],row['service_id']))

    first = {}
    for n, row in rows('stop_times',['trip_id','stop_sequence','departure_time']):
        with at('stop_times', n):
            key = row['trip_id']
            sequence = integer(row['stop_sequence'])
            if key not in trips:
                raise ValueError(f'unknown trip {key!r}')
            if key not in first or sequence < first[key][0]:
                first[key] = (sequence, row['departure_time'], n)
            elif sequence == first[key][0]:
                raise ValueError(f'duplicate origin stop_sequence for {key!r}')

    windows = defaultdict(list)
    for n, row in rows('frequencies',['trip_id','start_time','end_time','headway_secs'],True):
        with at('frequencies', n):
            key = row['trip_id']
            start, end = seconds(row['start_time']), seconds(row['end_time'])
            headway = integer(row['headway_secs'])
            kind = row.get('exact_times','')
            if key not in trips or end <= start or headway < 1 or kind not in ('','0','1'):
                raise ValueError(f'invalid frequency window for trip {key!r}')
            windows[key].append(Window(start,end,headway,'scheduled' if kind == '1' else 'headway'))

    origins = defaultdict(list)
    longest = 0
    for key, (route,service) in trips.items():
        if key not in first:
            raise ValueError(f'stop_times.txt: trip {key!r} has no stops')
        if key in windows:
            spans = sorted(windows[key], key=lambda w:w.start)
            if any(a.end > b.start for a,b in zip(spans, spans[1:])):
                raise ValueError(f'frequencies.txt: overlapping windows for {key!r}')
        else:
            _, departure, n = first[key]
            with at('stop_times', n):
                if not departure:
                    raise ValueError(f'trip {key!r} has no timed origin; on-demand or untimed origins unsupported')
                start = seconds(departure)
            spans = [Window(start,start+1,1,'fixed')]
        for span in spans:
            origins[service].append((route,key,span))
            longest = max(longest, span.end-1)
    published = None
    for n, row in rows('feed_info', [], True):
        with at('feed_info',n):
            if row.get('feed_start_date') and row.get('feed_end_date'):
                published = tuple(datestamp(row[k]) for k in ('feed_start_date','feed_end_date'))
                if published[0] > published[1]:
                    raise ValueError('reversed publication range')
    return Feed(digest,zone,sorted(agencies),routes,rules,exceptions,origins,min(bounds),max(bounds),longest,published)
