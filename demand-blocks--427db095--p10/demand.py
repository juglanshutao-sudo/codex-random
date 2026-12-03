"""Audit fixed UTC demand blocks in a local Green Button XML export."""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from urllib.parse import urljoin

A = '{http://www.w3.org/2005/Atom}'
E = '{http://naesb.org/espi}'
BASE = '{http://www.w3.org/XML/1998/namespace}base'
MAX_BLOCKS = 200000


def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat().replace('+00:00', 'Z')


def instant(text):
    d = datetime.fromisoformat(text.replace('Z', '+00:00'))
    if d.tzinfo is None or d.microsecond:
        raise ValueError('时间须含 UTC 偏移且精确到整秒')
    return int(d.timestamp())


def number(element, key):
    nodes = element.findall(E + key)
    if len(nodes) != 1:
        raise ValueError(f'缺少或重复字段 {key}')
    raw = (nodes[0].text or '').strip(' \r\n\t')
    if len(nodes[0]) or not re.fullmatch(r'[+-]?[0-9]+', raw):
        raise ValueError(f'{key} 必须是 XML 十进制整数')
    return int(raw)


@dataclass
class Resource:
    data: ET.Element
    href: str
    related: set
    up: set
    title: str


def resources(filename):
    root = ET.parse(filename).getroot()
    if root.tag != A + 'feed':
        raise ValueError('需要 Atom feed')
    result = {}
    for entry in root.findall(A + 'entry'):
        data = entry.find(A + 'content')
        if data is None or len(data) != 1 or data[0].tag not in {
                E + t for t in ('MeterReading', 'ReadingType', 'IntervalBlock')}:
            continue
        base = urljoin(root.get(BASE, ''), entry.get(BASE, ''))
        links = defaultdict(set)
        for link in entry.findall(A + 'link'):
            href = link.get('href')
            if href:
                absolute = urljoin(urljoin(base, link.get(BASE, '')), href).rstrip('/')
                links[link.get('rel')].add(absolute)
        if len(links['self']) != 1:
            raise ValueError('资源须有唯一 self 链接')
        href = next(iter(links['self']))
        if href in result:
            raise ValueError(f'重复资源 {href}')
        result[href] = Resource(data[0], href, links['related'], links['up'],
                                entry.findtext(A + 'title', ''))
    return result


def period(el, name):
    nodes = el.findall(E + name)
    if len(nodes) != 1:
        raise ValueError(f'缺少或重复字段 {name}')
    node = nodes[0]
    start = number(node, 'start')
    end = start + number(node, 'duration')
    if end <= start:
        raise ValueError('duration 须大于 0')
    # Ensure all report endpoints fit the supported calendar.
    utc(start)
    utc(end)
    return start, end


@dataclass(frozen=True)
class Reading:
    start: int
    end: int
    value: int
    source: str
    outside_envelope: bool


def series(db, meter):
    types = [r for r in db.values() if r.data.tag == E + 'ReadingType'
             and (r.href in meter.related or meter.href in r.related)]
    if len(types) != 1:
        raise ValueError('所选电表须关联唯一 ReadingType')
    rtype = types[0]
    for key, allowed in {'accumulationBehaviour': {4}, 'uom': {72}, 'kind': {12},
                         'flowDirection': {1}, 'commodity': {1}}.items():
        if number(rtype.data, key) not in allowed:
            raise ValueError(f'不支持所选 ReadingType 的 {key}')
    exponent = number(rtype.data, 'powerOfTenMultiplier')
    if exponent not in {-12, -9, -6, -3, -1, 0, 1, 2, 3, 6, 9, 12}:
        raise ValueError('不支持该倍率')
    reads, extents, sources = [], [], {}
    meters = [r for r in db.values() if r.data.tag == E + 'MeterReading']
    for block in sorted(db.values(), key=lambda r: r.href):
        if block.data.tag != E + 'IntervalBlock':
            continue
        owners = [m.href for m in meters if (m.related & block.up
                  or block.href in m.related or m.href in block.related
                  or m.href in block.up)]
        if meter.href not in owners:
            continue
        if len(owners) != 1:
            raise ValueError(f'IntervalBlock 归属冲突 {block.href}')
        label = f'B{len(sources) + 1}'
        sources[label] = block.href
        extent = period(block.data, 'interval') if block.data.find(E + 'interval') is not None else None
        if extent:
            extents.append(extent)
        for i, el in enumerate(block.data.findall(E + 'IntervalReading'), 1):
            start, end = period(el, 'timePeriod')
            outside = bool(extent and (start < extent[0] or end > extent[1]))
            raw = number(el, 'value')
            if raw < 0:
                raise ValueError('正向增量不能为负值')
            reads.append(Reading(start, end, raw, f'{label}#{i}', outside))
            if not extent or outside:
                extents.append((start, end))
    return rtype.href, exponent, reads, extents, sources


def decimal_string(value):
    return format(Decimal(value.numerator) / Decimal(value.denominator), 'f')


def audit(db, meter, minutes, origin, window=None):
    width = minutes * 60
    if width <= 0:
        raise ValueError('块长须为正整分钟')
    typ, exponent, reads, extents, sources = series(db, meter)
    scale = Fraction(10) ** exponent
    report = dict(meter=meter.href, reading_type=typ, multiplier=exponent,
                  minutes=minutes, origin=utc(origin), source_blocks=sources,
                  reading_count=len(reads), ranking=[], excluded=[], peak_starts=[])
    if window is None and not extents:
        report['diagnostic'] = '无已关联且可定位的源区间'
        return report

    def index(t):
        return (t - origin) // width

    if window is None:
        begin, end = min(a for a, b in extents), max(b for a, b in extents)
    else:
        begin, end = window
        if begin >= end or (begin - origin) % width or (end - origin) % width:
            raise ValueError('账期两端须递增且与固定块界对齐')
    first, last = index(begin), index(end - 1)
    if last - first + 1 > MAX_BLOCKS:
        raise ValueError(f'需输出区块超过 {MAX_BLOCKS}')
    groups = defaultdict(list)
    touches = 0
    if window is not None:
        reads = [r for r in reads if r.start < end and r.end > begin]
        report['reading_count'] = len(reads)
    for r in sorted(reads, key=lambda x: (x.start, x.end, x.source)):
        left, right = max(first, index(r.start)), min(last, index(r.end - 1))
        touches += right - left + 1
        if touches > 2000000:
            raise ValueError('读数与窗口交集超过 2000000')
        for i in range(left, right + 1):
            groups[i].append(r)

    ranked = []
    for i in range(first, last + 1):
        a = origin + i * width
        b = a + width
        rows = groups[i]
        cursor, issues = a, []
        for r in rows:
            if r.outside_envelope:
                issues.append(dict(reason='outside_source_interval', record=r.source))
            if r.start < a or r.end > b:
                issues.append(dict(reason='cross_boundary', record=r.source))
            left, right = max(a, r.start), min(b, r.end)
            if left < cursor:
                issues.append(dict(reason='overlap', start=utc(left), end=utc(min(cursor, right))))
            elif left > cursor:
                issues.append(dict(reason='gap', start=utc(cursor), end=utc(left)))
            cursor = max(cursor, right)
        if cursor < b:
            issues.append(dict(reason='gap', start=utc(cursor), end=utc(b)))
        info = dict(start=utc(a), end=utc(b), records=[r.source for r in rows])
        if issues:
            report['excluded'].append(dict(**info, issues=issues))
            continue
        wh = sum(r.value for r in rows) * scale
        kw = wh * Fraction(3600, width * 1000)
        ranked.append((kw, dict(**info, wh=decimal_string(wh), kw=decimal_string(kw))))
    ranked.sort(key=lambda item: -item[0])
    report['ranking'] = [item for _, item in ranked]
    if ranked:
        report['peak_starts'] = [item['start'] for kw, item in ranked if kw == ranked[0][0]]
    else:
        report['diagnostic'] = '观测范围内无完整测量块'
    report['readings'] = {r.source: dict(start=utc(r.start), end=utc(r.end), raw=r.value) for r in reads}
    return report


def statement(report, begin, end, billed_kw):
    """Compare a reported line item with peak evidence in the same billing span."""
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', billed_kw):
        raise ValueError('--billed-kw 须为非负十进制 kW')
    claimed = Fraction(billed_kw)
    peaks = []
    peak_starts = set(report['peak_starts'])
    for block in report['ranking']:
        if block['start'] not in peak_starts:
            break
        records = [dict(id=row, **report['readings'][row]) for row in block['records']]
        peaks.append(dict(**block, contributors=records))
    observed = None
    delta = None
    if peaks:
        raw = sum(row['raw'] for row in peaks[0]['contributors'])
        observed = raw * Fraction(10) ** report['multiplier'] * Fraction(60, report['minutes'] * 1000)
        delta = observed - claimed
    if delta is None:
        verdict = 'no_complete_blocks'
    elif delta > 0:
        verdict = 'observed_above_statement'
    elif report['excluded']:
        verdict = 'insufficient_coverage'
    elif delta == 0:
        verdict = 'exact_match'
    else:
        verdict = 'observed_below_statement'
    return dict(meter=report['meter'], reading_type=report['reading_type'],
                multiplier=report['multiplier'], origin=report['origin'], minutes=report['minutes'],
                period_start=utc(begin), period_end=utc(end), stated_kw=billed_kw,
                verdict=verdict, expected_blocks=(end - begin) // (60 * report['minutes']),
                complete_blocks=len(report['ranking']), excluded=report['excluded'],
                observed_max_kw=None if observed is None else decimal_string(observed),
                observed_minus_stated_kw=None if delta is None else decimal_string(delta),
                peaks=peaks, source_blocks=report['source_blocks'])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('xml', type=Path)
    commands = p.add_subparsers(dest='command', required=True)
    commands.add_parser('meters', help='列出 MeterReading 资源地址')
    run = commands.add_parser('audit', help='固定块复算，JSON 输出到 stdout')
    claim = commands.add_parser('statement', help='按完整账期核对一项已列明的固定块峰值 kW')
    for command in (run, claim):
        command.add_argument('--meter', help='完整 self 链接；只有一表时可省略')
        command.add_argument('--minutes', required=True, type=int)
        command.add_argument('--origin', required=True, help='一个固定块边界，例如 2024-01-01T00:00:00Z')
    claim.add_argument('--from', dest='begin', required=True, help='账期起点（含，显式时区）')
    claim.add_argument('--until', required=True, help='账期终点（不含，显式时区）')
    claim.add_argument('--billed-kw', required=True, help='账单上的本期实测需量 kW')
    args = p.parse_args(argv)
    try:
        db = resources(args.xml)
        meters = {k: v for k, v in db.items() if v.data.tag == E + 'MeterReading'}
        if args.command == 'meters':
            print(json.dumps({k: m.title for k, m in meters.items()}, ensure_ascii=False, indent=2))
            return 0
        meter = args.meter if args.meter is not None else next(iter(meters)) if len(meters) == 1 else None
        if meter not in meters:
            raise ValueError('先用 meters 查询，指定唯一电表 self 链接')
        period_bounds = None
        if args.command == 'statement':
            period_bounds = (instant(args.begin), instant(args.until))
        result = audit(db, meters[meter], args.minutes, instant(args.origin), period_bounds)
        code = 0 if result['ranking'] else 3
        if period_bounds is not None:
            result = statement(result, *period_bounds, args.billed_kw)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return code
    except (ValueError, ET.ParseError, OSError, OverflowError) as err:
        print(f'输入错误：{err}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
