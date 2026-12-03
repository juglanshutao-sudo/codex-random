#!/usr/bin/env python3
"""Build a two-role accounting parent filing table from a GLEIF publication."""
import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET


ROLES = ('direct', 'ultimate')
RR_ROLES = {'IS_DIRECTLY_CONSOLIDATED_BY': 'direct', 'IS_ULTIMATELY_CONSOLIDATED_BY': 'ultimate'}
EX_ROLES = {r.upper() + '_ACCOUNTING_CONSOLIDATION_PARENT': r for r in ROLES}
OTHER_RELATIONS = {'IS_INTERNATIONAL_BRANCH_OF', 'IS_FUND-MANAGED_BY', 'IS_SUBFUND_OF', 'IS_FEEDER_TO'}
REASONS = {'NO_LEI', 'NATURAL_PERSONS', 'NON_CONSOLIDATING', 'NO_KNOWN_PERSON', 'NON_PUBLIC',
           'BINDING_LEGAL_COMMITMENTS', 'LEGAL_OBSTACLES', 'DISCLOSURE_DETRIMENTAL',
           'DETRIMENT_NOT_EXCLUDED', 'CONSENT_NOT_OBTAINED'}
LAYOUT = {
    'rr': ('rr', 'RelationshipData', 'Header', 'RelationshipRecords', 'RelationshipRecord'),
    'repex': ('repex', 'ReportingExceptionData', 'Header', 'ReportingExceptions', 'Exception'),
    'lei': ('leidata', 'LEIData', 'LEIHeader', 'LEIRecords', 'LEIRecord'),
}


@dataclass(frozen=True, order=True)
class Instant:
    second: datetime
    nanosecond: int

    def nanoseconds_since(self, other):
        delta = self.second - other.second
        return ((delta.days * 86400 + delta.seconds) * 10**9
                + self.nanosecond - other.nanosecond)


def instant(value):
    parts = re.fullmatch(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})', value)
    if not parts:
        raise ValueError(f'expected timezone-qualified CDF date-time, got {value!r}')
    wall, fraction, offset = parts.groups()
    digits = (fraction or '').rstrip('0')
    if len(digits) > 9:
        raise ValueError(f'fraction finer than one nanosecond: {value!r}')
    if offset != 'Z' and (offset[1:] > '14:00' or int(offset[-2:]) > 59):
        raise ValueError(f'invalid timezone offset: {offset!r}')
    try:
        second = datetime.fromisoformat(wall + offset.replace('Z', '+00:00')).astimezone(timezone.utc)
    except OverflowError as e:
        raise ValueError(f'timestamp outside supported UTC date range: {value!r}') from e
    return Instant(second, int(digits.ljust(9, '0')))


def check_lei(value):
    if re.fullmatch(r'[0-9A-Z]{18}[0-9]{2}', value):
        digits = ''.join(c if c.isdigit() else str(ord(c) - 55) for c in value)
        if int(digits) % 97 == 1:
            return value
    raise ValueError(f'invalid LEI format or check digits: {value!r}')


def read_watchlist(path):
    raw = path.read_bytes()
    ordered = {}
    for n, line in enumerate(raw.decode('utf-8-sig').splitlines(), 1):
        line = line.strip()
        if line and not line.startswith('#'):
            try:
                ordered[check_lei(line.upper())] = None
            except ValueError as e:
                raise ValueError(f'{path.name} line {n}: {e}') from e
    if not ordered:
        raise ValueError('watchlist contains no LEIs')
    return ordered, {'file': path.name, 'sha256': hashlib.sha256(raw).hexdigest(), 'entities': len(ordered)}


class DigestReader:
    def __init__(self, stream):
        self.stream = stream
        self.digest = hashlib.sha256()

    def read(self, n):
        data = self.stream.read(n)
        self.digest.update(data)
        return data


def field(node, path, ns, required=True):
    value = node.findtext(path, default='', namespaces=ns).strip()
    if required and not value:
        raise ValueError(f'missing {path}')
    return value


def values(node, path, ns):
    return [e.text.strip() for e in node.findall(path, ns) if e.text and e.text.strip()]


def read_cdf(kind, path, visit):
    """Detach completed records so bulk XML size does not bound the working set."""
    namespace, root_name, header_name, collection, item = LAYOUT[kind]
    uri = f'http://www.gleif.org/data/schema/{namespace}/2016'
    q = '{' + uri + '}'
    ns = {'': uri}
    stack = []
    header = {}
    seen_collection = False
    n = 0
    with path.open('rb') as source:
        stream = DigestReader(source)
        try:
            for event, node in ET.iterparse(stream, events=('start', 'end')):
                if event == 'start':
                    stack.append(node)
                    if len(stack) == 1 and node.tag != q + root_name:
                        raise ValueError(f'expected {root_name} in {uri}')
                    if len(stack) == 2 and node.tag == q + collection:
                        if seen_collection or not header:
                            raise ValueError('record collection repeated or missing preceding header')
                        seen_collection = True
                    continue
                if len(stack) == 2 and node.tag == q + header_name:
                    if header:
                        raise ValueError('repeated header')
                    content = field(node, 'FileContent', ns)
                    if content not in {'GLEIF_FULL_PUBLISHED', 'LOU_FULL_PUBLISHED'}:
                        raise ValueError(f'{content} is not a full published snapshot')
                    stamp = field(node, 'ContentDate', ns)
                    instant(stamp)
                    originator = field(node, 'Originator', ns, required=content.startswith('LOU_'))
                    header = {'file': path.name, 'content_date': stamp, 'file_content': content,
                              'originator': originator, 'records': int(field(node, 'RecordCount', ns))}
                elif len(stack) == 3 and stack[-2].tag == q + collection:
                    if node.tag != q + item:
                        raise ValueError(f'unexpected record element {node.tag}')
                    n += 1
                    try:
                        visit(node, ns, f'{kind}:{item}[{n}]', header)
                    except ValueError as e:
                        raise ValueError(f'{item}[{n}]: {e}') from e
                    stack[-2].remove(node)
                    node.clear()
                stack.pop()
        except (ValueError, ET.ParseError) as e:
            raise ValueError(f'{path.name}: {e}') from e
        if not seen_collection or n != header.get('records'):
            raise ValueError(f'{path.name}: parsed {n} records, header declared {header.get("records")}')
        header['sha256'] = stream.digest.hexdigest()
    return header


def relationship_fact(node, ns, ref, as_of):
    def get(path, required=True):
        return field(node, path, ns, required)

    target = get('Relationship/EndNode/NodeID')
    id_type = get('Relationship/EndNode/NodeIDType')
    if id_type == 'LEI':
        check_lei(target)
    rel = get('Relationship/RelationshipStatus')
    reg = get('Registration/RegistrationStatus')
    renewal = get('Registration/NextRenewalDate', False)
    initial = get('Registration/InitialRegistrationDate')
    updated = get('Registration/LastUpdateDate')
    registered_at, updated_at = instant(initial), instant(updated)
    periods = []
    windows = []
    for elem in node.findall('Relationship/RelationshipPeriods/RelationshipPeriod', ns):
        ptype = field(elem, 'PeriodType', ns)
        start = field(elem, 'StartDate', ns, False)
        end = field(elem, 'EndDate', ns, False)
        lo, hi = instant(start) if start else None, instant(end) if end else None
        if lo and hi and hi < lo:
            raise ValueError('period ends before it starts')
        periods.append({'type': ptype, 'start': start, 'end': end})
        if ptype == 'RELATIONSHIP_PERIOD':
            windows.append((lo, hi))
    flags = []
    if renewal and instant(renewal) < as_of:
        flags.append('RENEWAL_DUE_PASSED')
    if not windows:
        flags.append('NO_RELATIONSHIP_PERIOD')
    if target == get('Relationship/StartNode/NodeID'):
        disposition = 'uncertain'
        flags.append('SELF_PARENT')
    elif registered_at > as_of or updated_at > as_of or updated_at < registered_at:
        disposition = 'uncertain'
        flags.append('REGISTRATION_TIMELINE_INCONSISTENT')
    elif reg in {'ANNULLED', 'DUPLICATE', 'TRANSFERRED'}:
        disposition = 'excluded'
    elif rel == 'INACTIVE' or reg == 'RETIRED':
        disposition = 'ended'
    elif windows and not any((lo is None or lo <= as_of) and (hi is None or as_of <= hi) for lo, hi in windows):
        disposition = 'outside_period'
    elif rel != 'ACTIVE' or id_type != 'LEI' or reg not in {'PUBLISHED', 'LAPSED'}:
        disposition = 'uncertain'
    else:
        disposition = 'reported' if reg == 'PUBLISHED' else 'lapsed'
    return {'ref': ref, 'disposition': disposition, 'parent': target, 'id_type': id_type,
            'relationship_status': rel, 'registration_status': reg, 'periods': periods,
            'initial_registration': initial, 'last_update': updated, 'next_renewal': renewal,
            'flags': flags, 'validation_sources': get('Registration/ValidationSources', False),
            'validation_documents': values(node, 'Registration/ValidationDocuments', ns),
            'validation_references': values(node, 'Registration/ValidationReference', ns),
            'accounting_standards': [
                field(q, 'QualifierCategory', ns) for q in
                node.findall('Relationship/RelationshipQualifiers/RelationshipQualifier', ns)
                if field(q, 'QualifierDimension', ns) == 'ACCOUNTING_STANDARD']}


def classify(evidence):
    confirmed = {e['parent'] for e in evidence if e['disposition'] == 'reported'}
    exceptions = {tuple(sorted(set(e['reasons']))) for e in evidence if e['disposition'] == 'exception'}
    stale = {e['parent'] for e in evidence if e['disposition'] == 'lapsed'}
    uncertain = any(e['disposition'] == 'uncertain' for e in evidence)
    if len(confirmed) > 1 or len(exceptions) > 1 or (confirmed and exceptions):
        state = 'CONFLICT'
    elif uncertain or (stale and (exceptions or len(stale | confirmed) > 1)):
        state = 'AMBIGUOUS'
    elif confirmed:
        state = 'REPORTED'
    elif exceptions:
        state = 'EXCEPTION'
    elif stale:
        state = 'LAPSED'
    elif evidence:
        state = 'NOT_CURRENT'
    else:
        state = 'MISSING'
    return state, sorted(confirmed | stale), sorted({s for reasons in exceptions for s in reasons})


def build(rr, exceptions, watch, lei=None, as_of=None, max_skew_seconds=900):
    entities, _ = read_watchlist(watch)
    return build_for_entities(rr, exceptions, entities, lei, as_of, max_skew_seconds)


def build_for_entities(rr, exceptions, entities, lei=None, as_of=None, max_skew_seconds=900):
    facts = defaultdict(list)
    ignored = Counter()

    def relation(node, ns, ref, header):
        child = field(node, 'Relationship/StartNode/NodeID', ns)
        if child not in entities:
            return
        kind = field(node, 'Relationship/RelationshipType', ns)
        if kind in OTHER_RELATIONS:
            ignored[kind] += 1
            return
        if kind not in RR_ROLES:
            raise ValueError(f'unknown relationship type {kind}')
        if field(node, 'Relationship/StartNode/NodeIDType', ns) != 'LEI':
            raise ValueError('watchlisted child does not have node type LEI')
        facts[child, RR_ROLES[kind]].append(relationship_fact(node, ns, ref, instant(header['content_date'])))

    def exception(node, ns, ref, header):
        child = field(node, 'LEI', ns)
        if child not in entities:
            return
        kind = field(node, 'ExceptionCategory', ns)
        if kind not in EX_ROLES:
            raise ValueError(f'unknown exception category {kind}')
        reasons = values(node, 'ExceptionReason', ns)
        if not reasons or set(reasons) - REASONS:
            raise ValueError(f'missing or unknown exception reason: {reasons!r}')
        facts[child, EX_ROLES[kind]].append({'ref': ref, 'disposition': 'exception', 'reasons': reasons,
                                            'references': values(node, 'ExceptionReference', ns)})

    sources = {'rr': read_cdf('rr', rr, relation), 'repex': read_cdf('repex', exceptions, exception)}
    names = {}
    if lei is not None:
        wanted = set(entities)
        wanted.update(f['parent'] for items in facts.values() for f in items if f.get('id_type') == 'LEI')

        def name_record(node, ns, ref, header):
            code = field(node, 'LEI', ns)
            if code in wanted:
                if code in names:
                    raise ValueError(f'multiple name records for {code}')
                names[code] = {'legal_name': field(node, 'Entity/LegalName', ns),
                               'lei_registration_status': field(node, 'Registration/RegistrationStatus', ns),
                               'ref': ref}

        sources['lei'] = read_cdf('lei', lei, name_record)

    dates = [instant(s['content_date']) for s in sources.values()]
    snapshot_day = dates[0].second.date()
    if any(d.second.date() != snapshot_day for d in dates) or (as_of and as_of != snapshot_day):
        raise ValueError('content dates and --as-of must refer to the same UTC snapshot day')
    if len({(s['file_content'], s['originator']) for s in sources.values()}) != 1:
        raise ValueError('source publisher or scope differs across inputs')
    skew_ns = max(dates).nanoseconds_since(min(dates))
    skew = skew_ns / 10**9
    if max_skew_seconds < 0 or skew_ns > max_skew_seconds * 10**9:
        raise ValueError(f'source content dates span {skew:g}s; verify the publication and --max-skew-seconds')
    rows = []
    for child in entities:
        for role in ROLES:
            evidence = facts[child, role]
            status, parents, reasons = classify(evidence)
            rows.append({'child_lei': child, 'role': role, 'status': status,
                         'parent_ids': parents, 'exception_reasons': reasons, 'evidence': evidence})
    by_role = {role: dict(sorted(Counter(r['status'] for r in rows if r['role'] == role).items()))
               for role in ROLES}
    covered = sum(r['status'] in {'REPORTED', 'EXCEPTION'} for r in rows)
    return {'schema_version': 1, 'snapshot_day_utc': snapshot_day.isoformat(), 'source_skew_seconds': skew,
            'sources': sources, 'ignored_non_parent_records_for_watchlist': dict(sorted(ignored.items())),
            'summary': {'entities': len(entities), 'role_slots': len(rows), 'covered_slots': covered,
                        'covered_pct': round(100 * covered / len(rows), 2), 'by_role': by_role},
            'names': names, 'rows': rows}


def csv_report(report, stream):
    keys = ['snapshot_day_utc', 'child_lei', 'child_name', 'role', 'status', 'parent_ids', 'parent_names',
            'exception_reasons', 'rr_content_date', 'repex_content_date', 'evidence_refs', 'evidence_json']
    writer = csv.DictWriter(stream, fieldnames=keys, lineterminator='\n')
    writer.writeheader()
    for row in report['rows']:
        def name(code):
            return report['names'].get(code, {}).get('legal_name', '')
        entry = {k: row[k] for k in ('child_lei', 'role', 'status')}
        entry.update(snapshot_day_utc=report['snapshot_day_utc'], child_name=name(row['child_lei']),
                     parent_ids='|'.join(row['parent_ids']), parent_names='|'.join(name(p) for p in row['parent_ids']),
                     exception_reasons='|'.join(row['exception_reasons']),
                     rr_content_date=report['sources']['rr']['content_date'],
                     repex_content_date=report['sources']['repex']['content_date'],
                     evidence_refs='|'.join(e['ref'] for e in row['evidence']),
                     evidence_json=json.dumps(row['evidence'], ensure_ascii=False, separators=(',', ':')))
        writer.writerow(entry)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rr', required=True, type=Path, help='full, uncompressed RR-CDF 2.1 XML')
    ap.add_argument('--exceptions', required=True, type=Path, help='full Reporting Exceptions 2.1 XML')
    ap.add_argument('--watchlist', required=True, type=Path, help='UTF-8 text with one child LEI per line')
    ap.add_argument('--lei', type=Path, help='optional same-publication LEI-CDF 3.1 XML for names')
    ap.add_argument('--as-of', type=date.fromisoformat, help='require the sources to match this UTC snapshot day')
    ap.add_argument('--max-skew-seconds', type=int, default=900, help='maximum content time spread (default 900)')
    ap.add_argument('--format', choices=['csv', 'json'], default='csv')
    args = ap.parse_args()
    try:
        report = build(args.rr, args.exceptions, args.watchlist, args.lei, args.as_of, args.max_skew_seconds)
    except (OSError, ValueError) as e:
        ap.exit(2, f'filing map: {e}\n')
    if args.format == 'csv':
        csv_report(report, sys.stdout)
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
