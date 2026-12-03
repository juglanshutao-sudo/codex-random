#!/usr/bin/env python3
"""Place point and line events on explicitly measured WGS84 routes."""
import argparse
import csv
import json
import math
import os
import tempfile
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from decimal import MAX_EMAX, MIN_EMIN, Decimal, InvalidOperation, localcontext
from pathlib import Path


def measure(value):
    try:
        result = Decimal(value.strip())
    except InvalidOperation as error:
        raise ValueError(f'invalid M {value!r}') from error
    if not result.is_finite() or result.copy_abs() > Decimal('1e15'):
        raise ValueError(f'M must be finite and within ±1e15: {value!r}')
    return result


def records(path, required):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        names = reader.fieldnames or []
        if len(set(names)) != len(names) or any(not col for col in names):
            raise ValueError(f'{path}: duplicated or empty header field')
        if missing := set(required) - set(names):
            raise ValueError(f'{path}: missing fields {sorted(missing)}')
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f'{path}:{reader.line_num}: wrong field count')
            yield reader.line_num, row


@dataclass(frozen=True)
class Vertex:
    seq: int
    xy: tuple
    m: Decimal


class Run:
    """A continuous, non-strictly monotone span, ordered by increasing M."""
    def __init__(self, part, vertices):
        self.part = part
        if vertices[-1].m < vertices[0].m:
            vertices = vertices[::-1]
        self.vertices = vertices
        self.ms = [v.m for v in vertices]
        self.flat = set()
        for a, b in zip(vertices, vertices[1:]):
            if a.m > b.m:
                raise ValueError(f'{part} reverses M at seq {b.seq}; split the part at the turn')
            if abs(a.xy[0] - b.xy[0]) > 180:
                raise ValueError(f'{part} crosses the antimeridian; split it first')
            if a.m == b.m:
                self.flat.add(a.m)

    def at(self, m):
        i = bisect_left(self.ms, m)
        right = self.vertices[i]
        if right.m == m:
            return right.xy, (right.seq, right.seq)
        left = self.vertices[i - 1]
        with localcontext() as context:
            context.Emin, context.Emax = MIN_EMIN, MAX_EMAX
            fraction = float((m - left.m) / (right.m - left.m))
        xy = tuple(a + fraction * (b-a) for a, b in zip(left.xy, right.xy))
        return xy, (left.seq, right.seq)

    def clip(self, start, end):
        a, a_seq = self.at(start)
        b, b_seq = self.at(end)
        inside = [v.xy for v in self.vertices if start < v.m < end]
        coords = [a, *inside, b]
        trace = {'part': self.part, 'start_m': str(start), 'end_m': str(end),
                 'start_seq': a_seq, 'end_seq': b_seq}
        return coords, trace


def read_routes(path):
    parts = defaultdict(dict)
    for n, row in records(path, ['route','part','seq','lon','lat','m']):
        try:
            route, part = row['route'].strip(), row['part'].strip()
            if not route or not part:
                raise ValueError('empty route or part')
            seq = int(row['seq'])
            bucket = parts[(route, part)]
            if seq in bucket:
                raise ValueError(f'duplicate seq {seq} in {part}')
            if not row['m'].strip():
                bucket[seq] = None
                continue
            x, y = float(row['lon']), float(row['lat'])
            if not (-180 <= x <= 180 and -90 <= y <= 90):
                raise ValueError('invalid WGS84 longitude or latitude')
            bucket[seq] = Vertex(seq, (x, y), measure(row['m']))
        except (ValueError, ArithmeticError) as error:
            raise ValueError(f'{path}:{n}: {error}') from error
    routes = defaultdict(list)
    for (route, part), points in sorted(parts.items()):
        run = []
        for v in [*(value for _, value in sorted(points.items())), None]:
            if v is not None:
                run.append(v)
            elif run:
                routes[route].append(Run(part, run))
                run = []
    return routes


def same_location(a, b):
    # Accommodate binary rounding in two evaluations of one decimal location.
    return all(math.isclose(x, y, abs_tol=1e-12, rel_tol=0) for x, y in zip(a, b))


def result(code, message='', geometry=None, traces=None, gaps=None):
    return dict(status=code, detail=message, geometry=geometry,
                traces=traces or [], gaps=gaps or [])


def locate(runs, kind, a, b):
    if not runs:
        return result('unknown_route', 'No measured vertices for route')
    low, high = sorted([a,b])
    spans = []
    for run in runs:
        start, end = max(low, run.ms[0]), min(high, run.ms[-1])
        if end < start:
            continue
        if any(start <= m <= end for m in run.flat):
            return result('ambiguous_plateau', f'{run.part}: repeated M in closed interval {start}..{end}')
        spans.append((start, end, run))
    if not spans:
        return result('outside', 'Requested measures outside all parts',
                      gaps=[[str(low),str(high)]])
    spans.sort(key=lambda item:(item[0],item[1],item[2].part))
    # Independently labelled source parts can meet at exactly one identical location.
    for i, (s, e, run) in enumerate(spans):
        for s2, e2, other in spans[i+1:]:
            if s2 > e:
                break
            end = min(e, e2)
            if s2 != end or not same_location(run.at(s2)[0], other.at(s2)[0]):
                return result('ambiguous_parts', f'{run.part} and {other.part}: M {s2}..{end}')
    if kind == 'point':
        xy = spans[0][2].at(a)[0]
        trace = [{'part':r.part, 'm':str(a), 'seq':r.at(a)[1]} for _,_,r in spans]
        return result('located', geometry={'type':'Point','coordinates':xy}, traces=trace)
    lines, traces, gaps = [], [], []
    covered = low
    for s, e, run in spans:
        if s == e:
            continue
        if s > covered:
            gaps.append([str(covered),str(s)])
        covered = e
        line, trace = run.clip(s, e)
        if a > b:
            line.reverse()
            trace['start_m'], trace['end_m'] = trace['end_m'], trace['start_m']
            trace['start_seq'], trace['end_seq'] = trace['end_seq'], trace['start_seq']
        lines.append(line)
        traces.append(trace)
    if covered < high:
        gaps.append([str(covered),str(high)])
    if not lines:
        return result('no_line_coverage', 'Only isolated measure locations intersect', gaps=gaps)
    if a > b:
        lines.reverse()
        traces.reverse()
    geom = ({'type':'LineString','coordinates':lines[0]} if len(lines) == 1
            else {'type':'MultiLineString','coordinates':lines})
    return result('partial' if gaps else 'located', geometry=geom, traces=traces, gaps=gaps)


def part_layer(routes):
    features = []
    for route, runs in routes.items():
        for run in runs:
            vertices = sorted(run.vertices, key=lambda v: v.seq)
            coords = [v.xy for v in vertices]
            geometry = ({'type': 'Point', 'coordinates': coords[0]} if len(coords) == 1
                        else {'type': 'LineString', 'coordinates': coords})
            props = dict(route=route, part=run.part, min_m=str(run.ms[0]),
                         max_m=str(run.ms[-1]), first_seq=vertices[0].seq,
                         last_seq=vertices[-1].seq, vertices=len(vertices))
            features.append(dict(type='Feature', properties=props, geometry=geometry))
    return features


def write_geojson(path, features):
    collection = dict(type='FeatureCollection', features=features)
    path.write_text(json.dumps(collection, ensure_ascii=False, indent=2, allow_nan=False)+'\n',
                    encoding='utf-8')


def process(routes_path, events_path, out):
    routes = read_routes(routes_path)
    fields = ['id','route','type','from_m','to_m']
    seen, features, issues = set(), [], []
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise ValueError(f'output already exists: {out}; select a fresh directory')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        bundle = Path(tmp) / 'bundle'
        bundle.mkdir()
        for n, row in records(events_path, fields):
            event_id = row['id'].strip()
            if not event_id or event_id in seen:
                raise ValueError(f'{events_path}:{n}: empty or duplicate event ID')
            seen.add(event_id)
            kind = row['type'].strip()
            route = row['route'].strip()
            hint = row.get('part_hint', '').strip()
            runs = routes.get(route, [])
            candidates = []
            try:
                a = measure(row['from_m'])
                if kind == 'point' and not row['to_m'].strip():
                    b = a
                elif kind == 'line' and (b := measure(row['to_m'])) != a:
                    pass
                else:
                    raise ValueError('point needs blank to_m; line needs two distinct measures')
                low, high = sorted((a, b))
                candidates = sorted({run.part for run in runs
                                     if low <= run.ms[-1] and run.ms[0] <= high})
                selected = [run for run in runs if run.part == hint] if hint else runs
                if runs and hint and not selected:
                    r = result('unknown_part', f'No part {hint!r} on route {route!r}')
                else:
                    r = locate(selected, kind, a, b)
            except ValueError as error:
                r = result('invalid_event', str(error))
            if r['geometry']:
                props = dict(route=route, part_hint=hint, event_type=kind, from_m=row['from_m'],
                             to_m=row['to_m'], status=r['status'], source_spans=r['traces'],
                             missing_m=r['gaps'], attributes={k:v for k,v in row.items() if k not in fields and k != 'part_hint'})
                features.append(dict(type='Feature', id=event_id, properties=props, geometry=r['geometry']))
            if r['status'] != 'located':
                issues.append([n,event_id,row['route'],row['from_m'],row['to_m'],
                               r['status'],r['detail'],json.dumps(r['gaps']),hint,
                               json.dumps(candidates, ensure_ascii=False)])
        write_geojson(bundle/'events.geojson', features)
        write_geojson(bundle/'route-parts.geojson', part_layer(routes))
        with (bundle/'issues.csv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['csv_line','event_id','route','from_m','to_m','status','detail','missing_m',
                             'part_hint','candidate_parts'])
            writer.writerows(issues)
        os.rename(bundle,out)
    return f'{len(seen)} events, {len(features)} features, {len(issues)} rows to review'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('routes', type=Path)
    parser.add_argument('events', type=Path)
    parser.add_argument('output', type=Path, help='fresh output directory')
    args = parser.parse_args()
    try:
        print(process(args.routes,args.events,args.output))
    except (ValueError, OSError, csv.Error, ArithmeticError) as error:
        parser.exit(2, f'error: {error}\n')


if __name__ == '__main__':
    main()
