#!/usr/bin/env python3
"""Describe stock-manufacture candidates for individually attributed 16 mm marks."""
import argparse
import csv
import json
import re
from fractions import Fraction
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
EDITION = 'Kodak TI-2660 (2013-04), commercial 16 mm symbols, US/GB/CA + FR/DE (1934–1939)'
PDF = 'https://www.kodak.com/content/products-brochures/Film/Guide-to-Identifying-Year-of-Manufacture-for-KODAK-Motion-Picture-Films.pdf'
SHARED_AFTER_1950 = ('US', 'GB', 'CA')
COUNTRIES = SHARED_AFTER_1950 + ('FR', 'DE')
SYMBOLS = {'O': '○', 'S': '□', 'T': '△', '+': '+', 'X': '×',
           'L': 'L', '-': '−', 'H': '◒', 'D': '◇'}
ALIASES = dict(zip('●○■□▲△×＋−—◆◇◒', 'OOSSTTX+--DDH'))
WORDS = dict(circle='O', square='S', triangle='T', plus='+', cross='X',
             corner='L', dash='-', semicircle='H', diamond='D')


def object_fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError('expected a JSON object')
    missing = set(required) - obj.keys()
    extra = obj.keys() - (set(required) | set(optional))
    if missing or extra:
        raise ValueError(f'missing {sorted(missing)}, unexpected {sorted(extra)}')


def string(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{name} must contain text')
    return value.strip()


def year(value):
    if type(value) is not int or not 1 <= value <= 9999:
        raise ValueError('expected integer year 1–9999')
    return value


def normalize(raw):
    # Keep every character in an unknown transcription. Never discard a question mark.
    if not raw:
        return None
    pieces = []
    for token in raw.split():
        if token.isascii() and token.lower() in WORDS:
            pieces.append(WORDS[token.lower()])
        else:
            for char in token:
                if char in ALIASES:
                    pieces.append(ALIASES[char])
                elif char.isascii() and char.upper() in SYMBOLS:
                    pieces.append(char.upper())
                else:
                    return None
    code = ''.join(pieces)
    return code if code and all(c in SYMBOLS for c in code) else None


def load_table():
    table = []
    with (BASE / 'data/kodak-ti2660-2013.csv').open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            for y in map(int, row['years'].split()):
                origins = SHARED_AFTER_1950 if row['origin'] == 'US' and y >= 1951 else [row['origin']]
                for origin in origins:
                    refs = [dict(label=row['location'], url=f'{PDF}#page={row["page"]}')]
                    if origin != row['origin']:
                        refs.append(dict(label=f'{origin} uses US symbols after 1950', url=f'{PDF}#page=1'))
                    table.append(dict(origin=origin, year=y, code=row['code'], sources=refs))
    return table


def validate_item(item):
    object_fields(item, ('id', 'manufacturer', 'gauge_mm', 'origin', 'mark', 'attribution',
                        'source'), ('evidence', 'notes', 'mark_format', 'film_m_gap'))
    for k in ('id', 'source', 'attribution'):
        string(item[k], k)
    for k in ('manufacturer', 'origin', 'mark'):
        if item[k] is not None:
            string(item[k], k)
    if 'film_m_gap' in item:
        gap = item['film_m_gap']
        object_fields(gap, ('inches', 'verified', 'source'))
        string(gap['source'], 'film_m_gap source')
        if type(gap['verified']) is not bool:
            raise ValueError('film_m_gap verified must be boolean')
        inches = gap['inches']
        if inches is not None:
            if not isinstance(inches, str) or not re.fullmatch(r'[0-9]{1,8}(?:/[0-9]{1,8}|[.][0-9]{1,8})?', inches):
                raise ValueError('film_m_gap inches must be null or a positive inch fraction/decimal string')
            try:
                distance = Fraction(inches)
            except ZeroDivisionError as err:
                raise ValueError('film_m_gap denominator must be positive') from err
            if distance <= 0:
                raise ValueError('film_m_gap must be positive')
    if 'notes' in item:
        string(item['notes'], 'notes')
    gauge = item['gauge_mm']
    if gauge is not None and (type(gauge) not in (int, float) or not 0 < gauge < 1000):
        raise ValueError('gauge_mm must be null or a width in mm')
    if item.get('mark_format', 'symbols') not in ('symbols', 'literal', 'unknown'):
        raise ValueError('mark_format must be symbols, literal or unknown')
    if item['attribution'] not in ('carrier', 'printed_through', 'uncertain'):
        raise ValueError('attribution must be carrier, printed_through or uncertain')
    if not isinstance(item.get('evidence', []), list):
        raise ValueError('evidence must be an array')
    for ev in item.get('evidence', []):
        object_fields(ev, ('kind', 'earliest', 'latest', 'verified', 'source'))
        if ev['kind'] not in ('acquisition', 'manufacture', 'context'):
            raise ValueError('unknown evidence kind')
        if type(ev['verified']) is not bool:
            raise ValueError('verified must be boolean')
        string(ev['source'], 'evidence source')
        lo, hi = ev['earliest'], ev['latest']
        if lo is not None:
            year(lo)
        if hi is not None:
            year(hi)
        if lo is None and hi is None:
            raise ValueError('an evidence range needs at least one bound')
        if lo is not None and hi is not None and lo > hi:
            raise ValueError('range begins after it ends')


def excludes(ev, y):
    if not ev['verified'] or ev['kind'] == 'context':
        return False
    if ev['kind'] == 'manufacture' and ev['earliest'] is not None and y < ev['earliest']:
        return True
    return ev['latest'] is not None and y > ev['latest']


def period_for(row, gap):
    # TI-2660 p2 applies this measurement only to the FR/DE 1934–1939 table.
    if row['origin'] not in ('FR', 'DE') or not 1934 <= row['year'] <= 1939:
        return None
    period = dict(months=None, state='unmeasured', rule_source=f'{PDF}#page=2')
    if gap is None:
        return period
    period['observation_source'] = gap['source']
    if gap['inches'] is None:
        return period
    if not gap['verified']:
        period['state'] = 'unverified'
        return period
    month_ranges = {Fraction(1, 16): [1, 6], Fraction(3, 16): [7, 12]}
    months = month_ranges.get(Fraction(gap['inches']))
    period.update(months=months, state='matched' if months else 'unlisted_spacing')
    return period


def evaluate(item, table):
    validate_item(item)
    is_symbol = item.get('mark_format', 'symbols') == 'symbols'
    code = normalize(item['mark']) if is_symbol else None
    origin = (item['origin'] or '').strip().upper()
    if origin == 'UK':
        origin = 'GB'
    result = dict(observation=item, normalized_mark=code, status='unresolved',
                  years=[], surviving=[], excluded=[], review=[])
    review = result['review']
    if (item['manufacturer'] or '').strip().casefold() != 'kodak':
        review.append('需确认厂商为 Kodak。')
    if item['gauge_mm'] != 16:
        review.append('此表仅收录普通商业 16 mm 胶片，需确认片幅。')
    if origin and origin not in COUNTRIES:
        review.append('此生产地尚无收录。')
    if item['attribution'] != 'carrier':
        review.append('需确认符号属于当前片段的物理片基。')
    if not is_symbol:
        review.append('此表只解释图形边码。保留实见文字或未确定格式供复查。')
    elif code is None:
        review.append('边码未读全或包含字典外符号，请复核原始转录和方向。')
    if review:
        return result
    rows = [r for r in table if r['code'] == code and (not origin or r['origin'] == origin)]
    if not origin:
        review.append('生产地未知。取美、英、加和 1934–1939 法、德收录行的并集。其他地域或年代仍待核查。')
    for row in sorted(rows, key=lambda r: (r['year'], r['origin'])):
        row = dict(row, within_year=period_for(row, item.get('film_m_gap')))
        ruled_out = [n for n, ev in enumerate(item.get('evidence', []), 1) if excludes(ev, row['year'])]
        if ruled_out:
            result['excluded'].append(dict(**row, evidence_numbers=ruled_out))
        else:
            result['surviving'].append(row)
    years = sorted({r['year'] for r in result['surviving']})
    result['years'] = years
    if not rows:
        result['status'] = 'no_table_match'
        review.append('收录范围内无相符行，请检查符号顺序、标记类型及生产地。')
    elif not years:
        result['status'] = 'evidence_conflict'
        review.append('外部证据排除了全部表内候选，请核实凭证是否属于此片段。')
    elif len(years) == 1:
        result['status'] = 'one_in_scope'
    else:
        result['status'] = 'ambiguous'
    return result


def analyze(doc):
    object_fields(doc, ('case', 'observations'))
    string(doc['case'], 'case')
    entries = doc['observations']
    if not isinstance(entries, list) or not entries:
        raise ValueError('observations must be a non-empty array')
    table = load_table()
    results = []
    ids = set()
    for n, item in enumerate(entries, 1):
        try:
            result = evaluate(item, table)
            ident = item['id'].strip()
            if ident in ids:
                raise ValueError(f'duplicate id {ident}')
            ids.add(ident)
            results.append(result)
        except ValueError as err:
            raise ValueError(f'observation {n}: {err}') from err
    return dict(case=doc['case'], edition=EDITION, results=results)


def report(data):
    lines = [data['case'], data['edition'], '年份均指片基制造年。']
    for r in data['results']:
        obs = r['observation']
        years = ' / '.join(map(str, r['years'])) or '—'
        lines += ['', f"{obs['id']}  |  {obs['mark'] or '未录'}  |  {r['status']}  |  {years}",
                  '观察来源  ' + obs['source']]
        if obs.get('notes'):
            lines.append(obs['notes'])
        if 'film_m_gap' in obs:
            gap = obs['film_m_gap']
            lines.append(f"  FILM 的 M 至首符号  {gap['inches'] or '未知'} 英寸  "
                         f"{'已核实' if gap['verified'] else '待核实'}  {gap['source']}")
        for n, ev in enumerate(obs.get('evidence', []), 1):
            use = ('仅记录' if not ev['verified'] or ev['kind'] == 'context'
                   or (ev['kind'] == 'acquisition' and ev['latest'] is None) else
                   '仅使用最晚年' if ev['kind'] == 'acquisition' else '使用制造年范围')
            lines.append(f"  [{n}] {ev['kind']} {ev['earliest'] or '…'}–{ev['latest'] or '…'}  {use}  {ev['source']}")
        for row in r['surviving'] + r['excluded']:
            reason = ('排除，证据 ' + ','.join(map(str, row['evidence_numbers']))
                      if 'evidence_numbers' in row else '保留')
            labels = ', '.join(s['label'] for s in row['sources'])
            period = row['within_year']
            precision = ''
            if period and period['months']:
                a, b = period['months']
                precision = f'  {a}–{b}月'
            elif period:
                precision = '  半年度待定（' + {
                    'unmeasured': '未测', 'unverified': '未核实',
                    'unlisted_spacing': '厂表未列此间距'
                }[period['state']] + '）'
            elif 'film_m_gap' in obs:
                precision = '  此候选无间距规则'
            lines.append(f"  {row['year']}  {row['origin']}{precision}  {reason}  ({labels})")
        lines.extend('  ' + x for x in r['review'])
    lines.extend(['', '表源  ' + PDF])
    return '\n'.join(lines)


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'duplicate JSON key {key!r}')
        obj[key] = value
    return obj


def parse_case(raw):
    return json.loads(raw, object_pairs_hook=unique_keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path, help='UTF-8 JSON case file')
    parser.add_argument('--json', action='store_true', help='emit candidate-level citations and original observations')
    args = parser.parse_args()
    try:
        result = analyze(parse_case(args.case.read_text(encoding='utf-8')))
    except (OSError, ValueError) as err:
        parser.exit(2, f'edge-year: {err}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) if args.json else report(result))


if __name__ == '__main__':
    main()
