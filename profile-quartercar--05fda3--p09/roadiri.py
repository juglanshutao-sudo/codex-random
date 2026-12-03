"""Audit regular two-track road profiles in physical chainage."""
import argparse
import csv
from fractions import Fraction
import json
import math
import sys
from pathlib import Path

import numpy as np

from model import SPEED, INIT_STANDARD_M, base_samples, has_initial_lead, interval_travel

UNITS = {'m': 1.0, 'mm': 0.001, 'cm': 0.01, 'ft': 0.3048, 'in': 0.0254, 'km': 1000.0}
SIDES = ('left', 'right')
METRICS = (*SIDES, 'paired')


def num(value, field):
    if isinstance(value, bool):
        raise ValueError(f'{field} must be a finite number')
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'{field} must be a finite number') from None
    if not math.isfinite(value):
        raise ValueError(f'{field} must be finite')
    return value


def validate(cfg, first, last):
    required = {'distance_unit', 'elevation_unit', 'sample_step_m', 'segment_edges_m',
                'window_m', 'window_step_m'}
    optional = {'stations', 'exclusions_m', 'init_m', 'event_threshold_m_per_km'}
    if not isinstance(cfg, dict) or required - cfg.keys() or cfg.keys() - required - optional:
        raise ValueError('config requires ' + ', '.join(sorted(required)) +
                         ' and permits optional ' + ', '.join(sorted(optional)))
    for key in ('distance_unit', 'elevation_unit'):
        if cfg[key] not in UNITS:
            raise ValueError(f'{key}: choose one of {", ".join(UNITS)}')
    for key in ('sample_step_m', 'window_m', 'window_step_m', 'init_m'):
        cfg[key] = num(cfg.get(key, INIT_STANDARD_M), key)
        if cfg[key] <= 0:
            raise ValueError(f'{key} must be positive')
    if 'event_threshold_m_per_km' in cfg:
        threshold = num(cfg['event_threshold_m_per_km'], 'event_threshold_m_per_km')
        if threshold <= 0:
            raise ValueError('event_threshold_m_per_km must be positive')
        cfg['event_threshold_m_per_km'] = threshold
    if cfg['sample_step_m'] > 0.25:
        raise ValueError('sample_step_m must be <= 0.25 m')
    edges = cfg['segment_edges_m']
    if not isinstance(edges, list) or len(edges) < 2:
        raise ValueError('segment_edges_m needs at least two ordered edges')
    edges = [num(v, 'segment edge') for v in edges]
    if any(b <= a for a, b in zip(edges, edges[1:])):
        raise ValueError('segment edges must strictly increase')
    cfg['segment_edges_m'] = edges
    exclusions = cfg.get('exclusions_m', [])
    if not isinstance(exclusions, list):
        raise ValueError('exclusions_m must be an array')
    merged = []
    pairs = []
    for interval in exclusions:
        if not isinstance(interval, list) or len(interval) != 2:
            raise ValueError('exclusions_m must contain [from_m,to_m] pairs')
        a, b = (num(v, 'exclusion bound') for v in interval)
        if a >= b:
            raise ValueError('exclusion bounds must increase')
        pairs.append((a, b))
    for a, b in sorted(pairs):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    cfg['exclusions_m'] = merged
    stations = cfg.get('stations', [])
    if not isinstance(stations, list):
        raise ValueError('stations must be an array of anchors')
    seen = set()
    for i, entry in enumerate(stations):
        if not isinstance(entry, dict) or set(entry) != {'at_m', 'station_m', 'direction', 'branch'}:
            raise ValueError('station anchor requires at_m, station_m, direction, branch')
        for key in ('at_m', 'station_m', 'direction'):
            entry[key] = num(entry[key], key)
        name = entry['branch']
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError('each station branch needs a unique nonempty name')
        seen.add(name)
        if entry['direction'] not in (-1, 1) or (i and entry['at_m'] <= stations[i-1]['at_m']):
            raise ValueError('station anchors must increase and direction must be +1 or -1')
    cfg['stations'] = stations
    if first is not None:
        tol = cfg['sample_step_m'] * 1e-5
        if edges[0] < first-tol or edges[-1] > last+tol:
            raise ValueError('segment edges outside collected distance')
        edges[0] = max(first, edges[0])
        edges[-1] = min(last, edges[-1])
        if edges[0] >= edges[1] or edges[-1] <= edges[-2]:
            raise ValueError('segment edges outside collected distance')


def load_rows(files, cfg):
    x, z, refs, catalog, duplicates = [], [], [], [], []
    for index, path in enumerate(files, 1):
        file_id = f'F{index}'
        catalog.append({'id': file_id, 'file': Path(path).name})
        with open(path, encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream, strict=True)
            if reader.fieldnames != ['distance', 'left', 'right']:
                raise ValueError(f'{path}: expected CSV header distance,left,right')
            records = 0
            for row in reader:
                ref = f'{file_id}:{reader.line_num}'
                if len(row) != 3 or None in row.values():
                    raise ValueError(f'{ref}: malformed CSV row')
                d = num(row['distance'], f'{ref} distance') * UNITS[cfg['distance_unit']]
                heights = [num(row[side], f'{ref} {side}') * UNITS[cfg['elevation_unit']]
                           if row[side].strip() else None for side in SIDES]
                if not math.isfinite(d) or any(v is not None and not math.isfinite(v) for v in heights):
                    raise ValueError(f'{ref}: unit conversion overflow')
                if x and d == x[-1] and records == 0 and heights == z[-1]:
                    duplicates.append({'retained': refs[-1], 'also_in': ref})
                elif x and d <= x[-1]:
                    raise ValueError(f'{ref}: distance must increase; conflicting or repeated endpoint')
                else:
                    x.append(d)
                    z.append(heights)
                    refs.append(ref)
                records += 1
            if not records:
                raise ValueError(f'{path}: empty profile')
    if len(x) < 2:
        raise ValueError('at least two distinct locations required')
    return np.array(x), np.array(z, dtype=float), refs, catalog, duplicates


def calculate_tracks(x, heights, cfg):
    dx = cfg['sample_step_m']
    delta = np.diff(x)
    gaps = delta >= dx * 1.5
    wrong = (~gaps) & (np.abs(delta-dx) > dx * 1e-5)
    if wrong.any():
        i = int(np.flatnonzero(wrong)[0])
        raise ValueError(f'irregular spacing {delta[i]:.9g} m after {x[i]:.9g} m; expected {dx:g} m')
    all_travel = np.full((len(delta), 2), np.nan)
    status = np.full((len(delta), 2), 'missing_endpoint', dtype='<U20')
    status[gaps] = 'acquisition_gap'
    runs = []
    for k, side in enumerate(SIDES):
        z = heights[:, k]
        connected = np.isfinite(z[:-1]) & np.isfinite(z[1:]) & ~gaps
        starts = np.flatnonzero(connected & ~np.r_[False, connected[:-1]])
        stops = np.flatnonzero(connected & ~np.r_[connected[1:], False]) + 1
        for a, b in zip(starts, stops):
            first, last = int(a), int(b)
            travel = interval_travel(z[a:b+1], dx, cfg['init_m'])
            ok = np.isfinite(travel)
            initialized = has_initial_lead(b-a, dx, cfg['init_m'])
            reason = 'filter_tail' if initialized else 'short_initialization'
            status[a:b, k] = np.where(ok, 'ok', reason)
            all_travel[a:b, k] = travel
            runs.append({'side': side, 'from_m': x[a], 'to_m': x[b],
                         'initialization': 'applied' if initialized else 'insufficient_lead',
                         'first_index': first, 'last_index': last})
    return all_travel, status, runs


def station_spans(a, b, anchors):
    active = None
    cuts = [a]
    for entry in anchors:
        if entry['at_m'] <= a:
            active = entry
        elif entry['at_m'] < b:
            cuts.append(entry['at_m'])
    cuts.append(b)
    starts = {s['at_m']: s for s in anchors}
    spans = []
    for lo, hi in zip(cuts, cuts[1:]):
        active = starts.get(lo, active)
        item = {'from_m': lo, 'to_m': hi, 'branch': active['branch'] if active else None}
        if active:
            item['station_from_m'], item['station_to_m'] = [
                active['station_m'] + active['direction'] * (v-active['at_m']) for v in (lo, hi)]
        spans.append(item)
    return spans


def window_grid(a, b, width, step):
    """Construct both edges from integer ticks of the configured decimal metre grid."""
    distances = [Fraction(str(n)) for n in (a, b, width, step)]
    scale = math.lcm(*(n.denominator for n in distances))
    first, last, span, stride = [n.numerator * (scale // n.denominator) for n in distances]
    count = max(0, (last - first - span) // stride + 1)
    if count > 1_000_000:
        raise ValueError('window grid exceeds one million starts; increase window_step_m')

    def coordinates(origin):
        ticks = range(origin, origin + count * stride, stride)
        return np.fromiter((tick / scale for tick in ticks), dtype=float, count=count)

    return coordinates(first), coordinates(first + span), span // stride


class Statistics:
    """Prefix integrals on a partition split at raw points and exclusion bounds."""
    def __init__(self, x, travel, cfg, refs):
        self.raw, self.refs, self.cfg = x, refs, cfg
        exclusions = cfg['exclusions_m']
        extra = [v for pair in exclusions for v in pair if x[0] < v < x[-1]]
        self.nodes = np.union1d(x, extra)
        widths = np.diff(self.nodes)
        starts = self.nodes[:-1]
        raw_index = np.searchsorted(x, starts, side='right') - 1
        allowed = np.ones(len(widths), dtype=bool)
        for a, b in exclusions:
            allowed[(starts >= a) & (starts < b)] = False
        values = travel[raw_index]
        rates = values / np.diff(x)[raw_index, None]
        rates = np.column_stack((rates, rates.mean(axis=1)))
        valid = allowed[:, None] & np.isfinite(rates)
        quantities = np.column_stack((allowed, valid, np.where(valid, rates, 0))) * widths[:, None]
        # Positive overlap with any invalid subinterval disqualifies a short window,
        # including exclusions much shorter than the floating point coverage tolerance.
        self.invalid_bounds = [(self.nodes[:-1][~col], self.nodes[1:][~col]) for col in valid.T]
        self.prefix = np.vstack((np.zeros(7), np.cumsum(quantities, axis=0)))

    def integral(self, points):
        return np.stack([np.interp(points, self.nodes, col) for col in self.prefix.T], axis=-1)

    def bounds(self, a, b):
        before = max(0, int(np.searchsorted(self.raw, a, 'right'))-1)
        after = min(len(self.raw)-1, int(np.searchsorted(self.raw, b, 'left')))
        return {'from_m': a, 'to_m': b, 'raw_bracket': [self.refs[before], self.refs[after]],
                'station_spans': station_spans(a, b, self.cfg['stations'])}

    def section(self, a, b):
        total = self.integral(b) - self.integral(a)
        row = self.bounds(a, b)
        row['eligible_m'] = float(total[0])
        for k, side in enumerate(METRICS):
            distance, travel = total[k+1], total[k+4]
            row[side] = {'covered_m': distance, 'suspension_travel_m': travel,
                         'iri_m_per_km': 1000*travel/distance if distance > 0 else None}
        return row

    def peak_location(self, starts, ends, scores, candidates):
        # IRI resolution is far below field precision; equivalent peaks use first chainage.
        peak_value = scores[candidates].max()
        tie = np.isclose(scores[candidates], peak_value, rtol=1e-12, atol=1e-9)
        i = candidates[np.flatnonzero(tie)[0]]
        row = self.bounds(starts[i], ends[i])
        row['iri_m_per_km'] = scores[i]
        return row

    def events(self, starts, ends, scores, qualifying, max_shift):
        if not qualifying.size:
            return []
        cuts = np.flatnonzero(np.diff(qualifying) > max_shift) + 1
        groups = np.split(qualifying, cuts)
        edges = np.asarray(self.cfg['segment_edges_m'])
        result = []
        for group in groups:
            a = starts[group[0]]
            b = ends[group[-1]]
            row = self.bounds(a, b)
            row['window_count'] = len(group)
            start_runs = np.split(group, np.flatnonzero(np.diff(group) > 1) + 1)
            row['qualifying_starts'] = [
                {'first_m': starts[g[0]], 'last_m': starts[g[-1]], 'count': len(g)}
                for g in start_runs]
            row['peak'] = self.peak_location(starts, ends, scores, group)
            begin = max(0, int(np.searchsorted(edges, a, 'right')) - 1)
            stop = int(np.searchsorted(edges, b, 'left'))
            row['section_overlaps'] = [
                {'section': k + 1, 'from_m': max(a, edges[k]), 'to_m': min(b, edges[k+1])}
                for k in range(begin, stop)]
            result.append(row)
        return result

    def peaks(self, a, b):
        width, step = self.cfg['window_m'], self.cfg['window_step_m']
        starts, ends, max_shift = window_grid(a, b, width, step)
        totals = self.integral(ends) - self.integral(starts)
        peaks = {}
        threshold = self.cfg.get('event_threshold_m_per_km')
        for k, side in enumerate(METRICS):
            invalid_starts, invalid_ends = self.invalid_bounds[k]
            # Count invalid intervals starting before each end and ending by each start.
            valid = (np.searchsorted(invalid_starts, ends, 'left') ==
                     np.searchsorted(invalid_ends, starts, 'right'))
            indices = np.flatnonzero(valid)
            scores = totals[:, k+4] * 1000 / width
            entry = {'complete_windows': len(indices), 'peak': None}
            if indices.size:
                entry['peak'] = self.peak_location(starts, ends, scores, indices)
            if threshold is not None:
                qualifying = np.flatnonzero(valid & (scores >= threshold))
                entry['qualifying_windows'] = len(qualifying)
                entry['events'] = self.events(starts, ends, scores, qualifying, max_shift)
            peaks[side] = entry
        return {'grid_starts': len(starts), 'width_m': width, 'step_m': step, **peaks}


def missing_ranges(x, status, refs):
    result = []
    for k, side in enumerate(SIDES):
        values = status[:, k]
        cuts = np.r_[0, np.flatnonzero(values[1:] != values[:-1]) + 1, len(values)]
        for a, b in zip(cuts, cuts[1:]):
            if values[a] != 'ok':
                result.append({'side': side, 'from_m': x[a], 'to_m': x[b], 'reason': str(values[a]),
                               'raw_bracket': [refs[a], refs[b]]})
    return result


def analyze(config, files):
    cfg = json.loads(Path(config).read_text(encoding='utf-8'))
    validate(cfg, None, None)
    x, heights, refs, catalog, duplicates = load_rows(files, cfg)
    validate(cfg, x[0], x[-1])
    travel, status, runs = calculate_tracks(x, heights, cfg)
    stats = Statistics(x, travel, cfg, refs)
    edges = cfg['segment_edges_m']
    for run in runs:
        run['raw_bracket'] = [refs[run.pop('first_index')], refs[run.pop('last_index')]]
    result = {'format': 'roadiri/1', 'config': cfg, 'model': {
        'speed_km_h': 80, 'tire_stiffness_per_s2': 653, 'suspension_stiffness_per_s2': 63.3,
        'damping_per_s': 6, 'mass_ratio': 0.15, 'forward_slope_steps': base_samples(cfg['sample_step_m']),
        'speed_m_s': SPEED, 'estimator': 'Sayers endpoint relative slope × interval length'},
        'sources': catalog, 'duplicate_endpoints': duplicates, 'sample_count': len(x),
        'runs': runs, 'unavailable': missing_ranges(x, status, refs),
        'overall': stats.section(edges[0], edges[-1]),
        'sections': [stats.section(a, b) for a, b in zip(edges, edges[1:])],
        'short_windows': stats.peaks(edges[0], edges[-1])}
    return result, (x, travel, status, refs)


def write_audit(path, data):
    x, travel, status, refs = data
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['from_m', 'to_m', 'from_row', 'to_row', 'left_status', 'right_status',
                         'left_travel_m', 'right_travel_m'])
        for i, pair in enumerate(travel):
            writer.writerow([x[i], x[i+1], refs[i], refs[i+1], *status[i],
                             *[v if np.isfinite(v) else '' for v in pair]])


def main():
    parser = argparse.ArgumentParser(description='按物理采集距离复核双轮迹 IRI、区段及短窗。')
    parser.add_argument('config', type=Path, help='项目口径 JSON')
    parser.add_argument('profiles', type=Path, nargs='+', help='按采集顺序排列的 CSV')
    parser.add_argument('--output', type=Path, help='JSON 报告，默认标准输出')
    parser.add_argument('--audit', type=Path, help='另存逐采集区间状态及悬架行程 CSV')
    args = parser.parse_args()
    try:
        inputs = {x.resolve() for x in [args.config, *args.profiles]}
        destinations = [x.resolve() for x in [args.output, args.audit] if x]
        if inputs.intersection(destinations) or len(destinations) != len(set(destinations)):
            raise ValueError('output paths must differ from each other and all input files')
        report, audit = analyze(args.config, args.profiles)
        payload = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + '\n'
        if args.audit:
            write_audit(args.audit, audit)
        if args.output:
            args.output.write_text(payload, encoding='utf-8')
        else:
            sys.stdout.write(payload)
    except (ValueError, TypeError, OSError, csv.Error) as exc:
        parser.exit(2, f'roadiri: {exc}\n')


if __name__ == '__main__':
    main()
