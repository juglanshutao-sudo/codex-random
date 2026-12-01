"""Sample-indexed instrument response coverage for miniSEED 2 and StationXML 1.x."""
import argparse
import calendar
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction

from pymseed import MS3Record
from pymseed.exceptions import PymseedError
from pymseed.util import sourceid2nslc

NS = '{http://www.fdsn.org/xml/station/1}'
STAMP = re.compile(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d+)?(Z|[+-]\d\d:\d\d)?')
FIELDS = ['record', 'waveform', 'byte_offset', 'byte_length', 'sha256', 'nslc',
          'record_start_utc', 'rate_hz', 'slice', 'start_index', 'stop_index',
          'samples', 'first_unix_s', 'last_unix_s', 'status', 'reason', 'candidates']


def instant(s):
    if s is None:
        return None
    match = STAMP.fullmatch(s)
    if not match:
        raise ValueError(f'invalid ISO 8601 timestamp {s!r}')
    main, frac, zone = match.groups()
    value = datetime.fromisoformat(main + ('+00:00' if zone in (None, 'Z') else zone))
    return calendar.timegm(value.utctimetuple()) + Fraction(frac or '0')


def decimal_rate(s):
    rate = Fraction(s.strip())
    if rate < 0:
        raise ValueError(f'expected nonnegative sample rate, received {s!r}')
    return rate


@dataclass
class Epoch:
    id: str
    start: Fraction | None
    end: Fraction | None
    rate: Fraction | None
    response: bool
    info: dict


def intersect_bounds(bounds, ident):
    starts, ends = [], []
    for a, b in bounds:
        start, end = instant(a), instant(b)
        if start is not None:
            starts.append(start)
        if end is not None:
            ends.append(end)
        if start is not None and end is not None and start > end:
            raise ValueError(f'{ident}: reversed epoch {a} to {b}')
    return max(starts, default=None), min(ends, default=None)


def inventory(path):
    raw = path.read_bytes()
    root = ET.fromstring(raw)
    if root.tag != NS + 'FDSNStationXML':
        raise ValueError('expected FDSNStationXML in the FDSN station/1 namespace')
    by_id, by_key = {}, defaultdict(list)
    for n, net in enumerate(root.findall(NS + 'Network'), 1):
        for s, sta in enumerate(net.findall(NS + 'Station'), 1):
            for c, cha in enumerate(sta.findall(NS + 'Channel'), 1):
                nodes = (net, sta, cha)
                key = (net.attrib['code'], sta.attrib['code'], cha.attrib['locationCode'], cha.attrib['code'])
                ident = f'n{n}.s{s}.c{c}'
                bounds = [[x.get('startDate'), x.get('endDate')] for x in nodes]
                start, end = intersect_bounds(bounds, ident)
                possible = start is None or end is None or start <= end
                rate_text = cha.findtext(NS + 'SampleRate')
                ratio = cha.find(NS + 'SampleRateRatio')
                rate = decimal_rate(rate_text) if rate_text is not None else None
                if ratio is not None:
                    num = int(ratio.findtext(NS+'NumberSamples', ''))
                    den = int(ratio.findtext(NS+'NumberSeconds', ''))
                    if min(num, den) <= 0:
                        raise ValueError(f'{ident}: rate ratio must have positive numerator and denominator')
                    rate = Fraction(num, den)
                response = cha.find(NS+'Response')
                present = response is not None and any(
                    response.find(NS+name) is not None for name in ('Stage', 'InstrumentSensitivity', 'InstrumentPolynomial'))
                xpath = f'/s:FDSNStationXML/s:Network[{n}]/s:Station[{s}]/s:Channel[{c}]'
                info = dict(nslc='.'.join(key), channel_xpath=xpath,
                            response_xpath=xpath+'/s:Response' if present else None,
                            network_bounds=bounds[0], station_bounds=bounds[1], channel_bounds=bounds[2],
                            effective_start_unix_s=str(start) if start is not None else None,
                            effective_end_unix_s=str(end) if end is not None else None,
                            valid_intersection=possible, sample_rate_text=rate_text,
                            rate_hz=str(rate) if rate is not None else None)
                epoch = Epoch(ident, start, end, rate, present, info)
                by_id[ident] = info
                if possible:
                    by_key[key].append(epoch)
    return by_key, by_id, hashlib.sha256(raw).hexdigest()


def sample_rate(raw, order):
    """Keep the fixed-header factor/multiplier rational unless blockette 100 overrides."""
    factor, multiplier = struct.unpack_from(order+'hh', raw, 32)
    pos = struct.unpack_from(order+'H', raw, 46)[0]
    visited = set()
    override = None
    while pos:
        if pos < 48 or pos+4 > len(raw) or pos in visited:
            raise ValueError('invalid miniSEED blockette chain')
        visited.add(pos)
        kind, nxt = struct.unpack_from(order+'HH', raw, pos)
        if kind == 100:
            if pos + 12 > len(raw):
                raise ValueError('truncated sample-rate blockette')
            override = struct.unpack_from(order+'f', raw, pos+4)[0]
            if not math.isfinite(override) or override <= 0:
                raise ValueError('invalid rate in blockette 100')
        pos = nxt
    if override is not None:
        return Fraction(override), 'blockette100'
    if factor == 0 or multiplier == 0:
        raise ValueError('record has no positive sample clock')
    def quantity(x):
        return Fraction(x) if x > 0 else Fraction(1, -x)
    return quantity(factor) * quantity(multiplier), 'factor_multiplier'


def classify(active, moment, rate, ppm):
    if not active:
        return 'missing', 'no_epoch'
    if len(active) > 1:
        starts = [e.start for e in active if e.start is not None]
        ends = [e.end for e in active if e.end is not None]
        # A point-only joint intersection is a handover only if every pair
        # meets there. An overlapping pair plus a third endpoint stays ambiguous.
        ending = sum(e.end == moment and e.start != moment for e in active)
        starting = sum(e.start == moment and e.end != moment for e in active)
        points = sum(e.start == moment == e.end for e in active)
        if starts and ends and ending + starting + points == len(active) and ending <= 1 and starting <= 1:
            return 'boundary_review', 'closed_epochs_share_sample'
        return 'ambiguous', 'multiple_epochs'
    (e,) = active
    if not e.response:
        return 'missing', 'no_response'
    if e.rate is None:
        return 'rate_unknown', 'undeclared_metadata_rate'
    if abs(e.rate - rate) * 1_000_000 > rate * ppm:
        return 'rate_mismatch', 'declared_rate_disagrees'
    return 'unique', 'one_response'


def slices(start, rate, count, epochs, ppm):
    events = defaultdict(lambda: ([], []))
    events[0]
    events[count]
    for e in epochs:
        a = 0 if e.start is None else max(0, math.ceil((e.start-start)*rate))
        b = count if e.end is None else min(count, math.floor((e.end-start)*rate)+1)
        if a < b:
            events[a][0].append(e)
            events[b][1].append(e)
    active = {}
    indexes = sorted(events)
    for a,b in zip(indexes, indexes[1:]):
        additions, removals = events[a]
        for e in removals:
            del active[e.id]
        for e in additions:
            active[e.id] = e
        first = start + a / rate
        status, reason = classify(list(active.values()), first, rate, ppm)
        yield dict(start_index=a, stop_index=b, samples=b-a,
                   first_unix_s=str(first), last_unix_s=str(start+(b-1)/rate),
                   status=status, reason=reason, candidates=sorted(active))


@dataclass
class Clock:
    start: Fraction
    rate: Fraction
    source: str
    key: tuple


def record_clock(rec):
    if rec.formatversion != 2:
        raise ValueError('expected miniSEED 2')
    if rec.samplecnt <= 0 or rec.encoding == 0:
        raise ValueError('record contains no waveform samples')
    raw = rec.record
    if raw[26] == 60 or raw[36] & 0x30:
        raise ValueError('leap-second record requires a leap-aware time scale')
    swapped = rec.swapflag_dict()['header_swapped']
    order = '>' if (sys.byteorder == 'big') != swapped else '<'
    rate, rate_source = sample_rate(raw, order)
    return Clock(Fraction(rec.starttime, 10**9), rate, rate_source, sourceid2nslc(rec.sourceid))


def numbered_slices(clock, count, epochs, ppm):
    parts = slices(clock.start, clock.rate, count, epochs, ppm)
    return [dict(slice=i, **part) for i, part in enumerate(parts)]


def record_identity(rec, clock):
    return dict(byte_length=rec.reclen, nslc='.'.join(clock.key), record_start_utc=rec.starttime_str(),
                rate_hz=str(clock.rate), rate_source=clock.source, samples=rec.samplecnt)


def record_audit(rec, path, offset, seq, channels, ppm):
    clock = record_clock(rec)
    parts = numbered_slices(clock, rec.samplecnt, channels[clock.key], ppm)
    return dict(record=seq, waveform=str(path), byte_offset=offset,
                sha256=hashlib.sha256(rec.record).hexdigest(), **record_identity(rec, clock), slices=parts)


def audit(args):
    inputs = args.waveforms
    if len({p.resolve() for p in inputs}) != len(inputs):
        raise ValueError('the waveform list contains a duplicate path')
    dest = args.output
    if dest.exists():
        raise ValueError(f'output already exists: {dest}')
    if args.rate_ppm < 0:
        raise ValueError('rate tolerance must be nonnegative')
    channels, catalog, inv_hash = inventory(args.inventory)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix='.epochweave-', dir=dest.parent))
    totals = Counter()
    nrecords = 0
    try:
        with (tmp/'intervals.json').open('w', encoding='utf-8') as report, \
             (tmp/'intervals.csv').open('w', newline='', encoding='utf-8') as all_file, \
             (tmp/'exceptions.csv').open('w', newline='', encoding='utf-8') as exc_file:
            writers = [csv.DictWriter(f, FIELDS, extrasaction='ignore') for f in (all_file, exc_file)]
            for w in writers:
                w.writeheader()
            header = dict(schema=1, stationxml=str(args.inventory), stationxml_sha256=inv_hash,
                          rate_tolerance_ppm=str(args.rate_ppm), xpath_ns={'s': NS[1:-1]}, epochs=catalog)
            report.write(json.dumps(header, indent=2)[:-1] + ', "records": [\n')
            for path in inputs:
                offset = 0
                with MS3Record.from_file(path, skip_not_data=False) as stream:
                    for rec in stream:
                        try:
                            row = record_audit(rec, path, offset, nrecords, channels, args.rate_ppm)
                        except ValueError as e:
                            raise ValueError(f'{path} at byte {offset}: {e}') from e
                        if nrecords:
                            report.write(',\n')
                        json.dump(row, report)
                        for piece in row['slices']:
                            data = row | piece
                            data['candidates'] = '|'.join(piece['candidates'])
                            writers[0].writerow(data)
                            if piece['status'] != 'unique':
                                writers[1].writerow(data)
                            totals[piece['status']] += piece['samples']
                        offset += rec.reclen
                        nrecords += 1
                if offset == 0 or offset != path.stat().st_size:
                    raise ValueError(f'{path}: incomplete or empty miniSEED input')
            report.write('\n], "sample_counts": ' + json.dumps(totals, sort_keys=True) + '}\n')
        os.rename(tmp, dest)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    print(json.dumps(dict(records=nrecords, samples=sum(totals.values()), by_status=totals), sort_keys=True))


def tolerance(text):
    try:
        ppm = Fraction(text)
    except (ValueError, ZeroDivisionError) as e:
        raise ValueError('rate tolerance must be a finite nonnegative number with a nonzero denominator') from e
    if ppm < 0:
        raise ValueError('rate tolerance must be nonnegative')
    return ppm


def tolerance_arg(text):
    try:
        return tolerance(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from e


def catalog_epochs(report, key):
    result = []
    for ident, info in report['epochs'].items():
        if info['nslc'] != '.'.join(key):
            continue
        bounds = [info[name+'_bounds'] for name in ('network', 'station', 'channel')]
        a, b = intersect_bounds(bounds, ident)
        possible = a is None or b is None or a <= b
        if (info['effective_start_unix_s'], info['effective_end_unix_s'], info['valid_intersection']) != (
                str(a) if a is not None else None, str(b) if b is not None else None, possible):
            raise ValueError(f'{ident}: inconsistent effective bounds in report')
        if possible:
            rate = decimal_rate(info['rate_hz']) if info['rate_hz'] is not None else None
            result.append(Epoch(ident, a, b, rate, info['response_xpath'] is not None, info))
    return result


def read_verified_record(args, unpack):
    with args.report.open(encoding='utf-8') as f:
        report = json.load(f)
    if args.record < 0 or report['schema'] != 1:
        raise ValueError('expected schema 1 report and nonnegative record index')
    row = report['records'][args.record]
    offset, length = row['byte_offset'], row['byte_length']
    if type(offset) is not int or type(length) is not int or offset < 0 or length < 48:
        raise ValueError('invalid record byte range')
    with args.waveform.open('rb') as f:
        if offset + length > os.fstat(f.fileno()).st_size:
            raise ValueError('record byte range exceeds waveform length')
        f.seek(offset)
        raw = f.read(length)
    if hashlib.sha256(raw).hexdigest() != row['sha256']:
        raise ValueError('selected record SHA-256 differs from audit')
    rec = MS3Record.parse(raw, unpack_data=unpack)
    clock = record_clock(rec)
    identity = dict(record=args.record, **record_identity(rec, clock))
    for field, expected in identity.items():
        if row[field] != expected or type(row[field]) is not type(expected):
            raise ValueError(f'record {field} differs from waveform or requested ordinal')
    if args.inventory is None:
        epochs = catalog_epochs(report, clock.key)
    else:
        channels, source_catalog, digest = inventory(args.inventory)
        if digest != report['stationxml_sha256']:
            raise ValueError('supplied StationXML SHA-256 differs from audit')
        def for_channel(catalog):
            return {k: v for k, v in catalog.items() if v['nslc'] == identity['nslc']}
        if for_channel(report['epochs']) != for_channel(source_catalog) or report['xpath_ns'] != {'s': NS[1:-1]}:
            raise ValueError('epoch catalog for record differs from supplied StationXML')
        epochs = channels[clock.key]
    parts = numbered_slices(clock, rec.samplecnt, epochs, tolerance(report['rate_tolerance_ppm']))
    if parts != row['slices']:
        raise ValueError('record slices differ from verified sample clock and epoch catalog')
    return rec, clock, parts, epochs, row, report['stationxml_sha256']


def select(args):
    if args.slice < 0:
        raise ValueError('expected a nonnegative slice index')
    rec, clock, parts, _, _, _ = read_verified_record(args, unpack=True)
    part = parts[args.slice]
    if part['status'] != 'unique':
        raise ValueError(f"selection requires a unique response; got {part['status']}")
    if rec.numsamples != rec.samplecnt:
        raise ValueError('decoded sample count differs from record header')
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('sample_index', 'unix_seconds', 'value'))
    samples = rec.datasamples
    for i in range(part['start_index'], part['stop_index']):
        writer.writerow((i, str(clock.start + i / clock.rate), samples[i]))


def epoch_evidence(epoch):
    info = epoch.info
    bounds = {level: info[level+'_bounds'] for level in ('network', 'station', 'channel')}
    def limiting(which, value):
        if value is None:
            return []
        return [level for level, pair in bounds.items() if instant(pair[which]) == value]
    return dict(id=epoch.id, channel_xpath=info['channel_xpath'], response_xpath=info['response_xpath'],
                rate_hz=info['rate_hz'], original_bounds=bounds,
                effective_start_unix_s=info['effective_start_unix_s'],
                effective_end_unix_s=info['effective_end_unix_s'],
                start_limited_by=limiting(0, epoch.start), end_limited_by=limiting(1, epoch.end))


def explain(args):
    rec, clock, parts, epochs, row, xml_hash = read_verified_record(args, unpack=False)
    if not 0 <= args.sample < rec.samplecnt:
        raise ValueError('sample index outside the physical record')
    moment = clock.start + args.sample / clock.rate
    part = next(p for p in parts if p['start_index'] <= args.sample < p['stop_index'])
    candidates = [epoch_evidence(e) for e in epochs if e.id in part['candidates']]
    details = dict(nslc=row['nslc'], record=args.record, byte_offset=row['byte_offset'],
                   stationxml_sha256=xml_hash, xpath_ns={'s': NS[1:-1]},
                   record_sha256=row['sha256'], sample_index=args.sample, unix_seconds=str(moment),
                   rate_hz=str(clock.rate), rate_source=clock.source, status=part['status'],
                   reason=part['reason'], slice=part['slice'],
                   index_range=[part['start_index'], part['stop_index']], candidates=candidates)
    if part['reason'] == 'no_epoch':
        previous = [e for e in epochs if e.end is not None and e.end < moment]
        following = [e for e in epochs if e.start is not None and e.start > moment]
        def neighbors(items, bound, nearest):
            if not items:
                return []
            edge = nearest(getattr(e, bound) for e in items)
            return [dict(**epoch_evidence(e), distance_seconds=str(abs(moment-edge)))
                    for e in items if getattr(e, bound) == edge]
        details['nearest_previous'] = neighbors(previous, 'end', max)
        details['nearest_next'] = neighbors(following, 'start', min)
    print(json.dumps(details, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    au = sub.add_parser('audit', help='write interval, exception and provenance reports into a new directory')
    au.add_argument('inventory', type=Path)
    au.add_argument('waveforms', type=Path, nargs='+')
    au.add_argument('--output', '-o', required=True, type=Path)
    au.add_argument('--rate-ppm', type=tolerance_arg, default=Fraction(1))
    sel = sub.add_parser('select', help='decode a unique record slice as CSV')
    sel.add_argument('report', type=Path)
    sel.add_argument('waveform', type=Path)
    sel.add_argument('--record', type=int, required=True)
    sel.add_argument('--slice', type=int, required=True)
    sel.add_argument('--inventory', type=Path, help='verify assignments against the original StationXML')
    ex = sub.add_parser('explain', help='trace one sample assignment against the original StationXML')
    ex.add_argument('report', type=Path)
    ex.add_argument('waveform', type=Path)
    ex.add_argument('inventory', type=Path)
    ex.add_argument('--record', type=int, required=True)
    ex.add_argument('--sample', type=int, required=True)
    args = parser.parse_args()
    try:
        {'audit': audit, 'select': select, 'explain': explain}[args.command](args)
    except (ValueError, TypeError, ZeroDivisionError, KeyError, IndexError, OSError, struct.error, ET.ParseError, PymseedError) as e:
        parser.exit(2, f'epochweave: {e}\n')


if __name__ == '__main__':
    main()
