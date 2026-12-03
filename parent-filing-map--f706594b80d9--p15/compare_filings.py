#!/usr/bin/env python3
"""Compare two native GLEIF full publications, one child and filing role at a time."""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from filing_map import build_for_entities, instant, read_watchlist


REVIEW_STATES = {'CONFLICT', 'AMBIGUOUS'}


def timestamp_key(text):
    if not text:
        return ''
    value = instant(text)
    return f'{value.second.isoformat()}@{value.nanosecond:09}'


def normalized_fact(fact):
    """Canonicalize CDF time values and unordered lists; keep original evidence for display."""
    out = {}
    for key, value in fact.items():
        if key == 'ref':
            continue
        if key in {'initial_registration', 'last_update', 'next_renewal'}:
            out[key] = timestamp_key(value)
        elif key == 'periods':
            out[key] = sorted((p['type'], timestamp_key(p['start']), timestamp_key(p['end'])) for p in value)
        elif isinstance(value, list):
            out[key] = sorted(value)
        else:
            out[key] = value
    return out


def signature(facts, omit=()):
    return sorted(json.dumps({k: v for k, v in f.items() if k not in omit}, sort_keys=True) for f in facts)


def observation_change(before, after):
    old, new = before['status'], after['status']
    if old == new == 'MISSING':
        return 'NO_EVIDENCE_BOTH'
    if new == 'MISSING':
        return 'EVIDENCE_ABSENT_AFTER'
    if old == 'MISSING':
        return 'EVIDENCE_FIRST_OBSERVED'

    if old == new == 'REPORTED' and before['parent_ids'] != after['parent_ids']:
        return 'REPORTED_PARENT_CHANGED'
    if (old, new) == ('REPORTED', 'EXCEPTION'):
        return 'FILING_TO_EXCEPTION'
    if (old, new) == ('EXCEPTION', 'REPORTED'):
        return 'EXCEPTION_TO_REPORTED'
    if old == new == 'EXCEPTION' and before['exception_reasons'] != after['exception_reasons']:
        return 'EXCEPTION_REASONS_CHANGED'

    a = [normalized_fact(f) for f in before['evidence']]
    b = [normalized_fact(f) for f in after['evidence']]
    if signature(a) == signature(b):
        return 'UNCHANGED'
    if signature(a, ('disposition', 'flags')) == signature(b, ('disposition', 'flags')):
        if any(f['disposition'] == 'outside_period' for f in a + b) and (
                sorted(f['disposition'] for f in a) != sorted(f['disposition'] for f in b)):
            return 'RELATIONSHIP_TIME_BOUNDARY'
        return 'AS_OF_FLAGS_CHANGED'
    if old != new:
        return 'FILING_STATUS_CHANGED'
    if signature(a, ('periods',)) == signature(b, ('periods',)):
        return 'PERIOD_EVIDENCE_REVISED'
    return 'EVIDENCE_REVISED'


def coverage(rows):
    n = len(rows)
    covered = sum(r['status'] in {'REPORTED', 'EXCEPTION'} for r in rows)
    return {'covered': covered, 'slots': n, 'percent': round(100 * covered / n, 2) if n else None}


def summarize_side(report, watch_metadata):
    return {'snapshot_day_utc': report['snapshot_day_utc'], 'sources': report['sources'],
            'watchlist': watch_metadata,
            'summary': report['summary']}


def compare(before, after, before_watch, after_watch, mode):
    # A comparison describes consecutive observations supplied by the caller; other releases may exist between them.
    before_times = [instant(s['content_date']) for s in before['sources'].values()]
    after_times = [instant(s['content_date']) for s in after['sources'].values()]
    if max(before_times) >= min(after_times):
        raise ValueError('after publication must be strictly later than before (all input content dates)')
    a_src, b_src = before['sources']['rr'], after['sources']['rr']
    # GLEIF_FULL_PUBLISHED already specifies global scope; Originator is optional for GLEIF.
    same_scope = a_src['file_content'] == b_src['file_content']
    if a_src['file_content'] == 'LOU_FULL_PUBLISHED':
        same_scope = same_scope and a_src['originator'] == b_src['originator']

    a = {(r['child_lei'], r['role']): r for r in before['rows']}
    b = {(r['child_lei'], r['role']): r for r in after['rows']}
    common = a.keys() & b.keys()
    comparable = common if same_scope else set()
    rows = []
    for key in sorted(a.keys() | b.keys()):
        prev, curr = a.get(key), b.get(key)
        sides = {'before': prev, 'after': curr}
        review_sides = [side for side, row in sides.items() if row and row['status'] in REVIEW_STATES]
        missing_sides = [side for side, row in sides.items() if row and row['status'] == 'MISSING']
        if prev is None:
            event = 'WATCHLIST_ENTERED'
        elif curr is None:
            event = 'WATCHLIST_LEFT'
        elif not same_scope:
            event = 'PUBLICATION_SCOPE_CHANGED'
        elif review_sides:
            event = 'REVIEW_REQUIRED'
        else:
            event = observation_change(prev, curr)
        rows.append({'child_lei': key[0], 'role': key[1], 'observation': event,
                     'review_required': bool(review_sides), 'review_sides': review_sides,
                     'missing_sides': missing_sides, 'before': prev, 'after': curr})

    review = {'required_slots': sum(r['review_required'] for r in rows),
              'comparable_review_slots': sum(r['observation'] == 'REVIEW_REQUIRED' for r in rows)}
    for side in ('before', 'after'):
        review[side] = dict(sorted(Counter(r[side]['status'] for r in rows if side in r['review_sides']).items()))
    return {'schema_version': 2, 'watchlist_mode': mode, 'same_publication_scope': same_scope,
            'before': summarize_side(before, before_watch), 'after': summarize_side(after, after_watch),
            'comparison': {'union_slots': len(rows), 'common_watchlist_slots': len(common),
                           'entered_slots': len(b.keys() - a.keys()), 'left_slots': len(a.keys() - b.keys()),
                           'comparable_slots': len(comparable),
                           'before_coverage_on_comparable_slots': coverage([a[k] for k in comparable]),
                           'after_coverage_on_comparable_slots': coverage([b[k] for k in comparable]),
                           'review': review,
                           'observations': dict(sorted(Counter(row['observation'] for row in rows).items()))},
            'rows': rows}


def write_csv(report, stream):
    base = ['child_lei', 'role', 'observation', 'review_required', 'review_sides', 'missing_sides',
            'watchlist_mode', 'same_publication_scope']
    cols = ['rr_content_date', 'repex_content_date', 'scope', 'originator', 'status', 'parent_ids',
            'exception_reasons', 'evidence_refs', 'evidence_json']
    writer = csv.DictWriter(stream, fieldnames=base+[f'{p}_{c}' for p in ('before', 'after') for c in cols],
                            lineterminator='\n')
    writer.writeheader()
    for row in report['rows']:
        item = {k: row[k] for k in ('child_lei', 'role', 'observation')}
        item.update(review_required=row['review_required'], review_sides='|'.join(row['review_sides']),
                    missing_sides='|'.join(row['missing_sides']))
        item.update({k: report[k] for k in ('watchlist_mode', 'same_publication_scope')})
        for side in ('before', 'after'):
            sources = report[side]['sources']
            obs = row[side]
            vals = [sources['rr']['content_date'], sources['repex']['content_date'],
                    sources['rr']['file_content'], sources['rr']['originator'],
                    obs['status'] if obs else 'OUTSIDE_WATCHLIST',
                    '|'.join(obs['parent_ids']) if obs else '',
                    '|'.join(obs['exception_reasons']) if obs else '',
                    '|'.join(f['ref'] for f in obs['evidence']) if obs else '',
                    json.dumps(obs['evidence'], ensure_ascii=False, separators=(',', ':')) if obs else '']
            item.update({f'{side}_{k}': v for k, v in zip(cols, vals)})
        writer.writerow(item)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for side in ('before', 'after'):
        ap.add_argument(f'--{side}-rr', type=Path, required=True, help='native full RR-CDF XML')
        ap.add_argument(f'--{side}-exceptions', type=Path, required=True, help='native full RepEx XML')
        ap.add_argument(f'--{side}-watchlist', type=Path, help='membership at this observation')
    ap.add_argument('--watchlist', type=Path, help='apply one fixed roster to both releases')
    ap.add_argument('--max-skew-seconds', type=int, default=900, help='maximum within-release content time spread')
    ap.add_argument('--format', choices=['csv', 'json'], default='csv')
    args = ap.parse_args()
    if args.watchlist and not (args.before_watchlist or args.after_watchlist):
        a_watch = b_watch = args.watchlist
        mode = 'fixed'
    elif not args.watchlist and args.before_watchlist and args.after_watchlist:
        a_watch, b_watch = args.before_watchlist, args.after_watchlist
        mode = 'release_specific'
    else:
        ap.error('supply --watchlist alone, or both --before-watchlist and --after-watchlist')
    try:
        a = read_watchlist(a_watch)
        b = a if mode == 'fixed' else read_watchlist(b_watch)
        before = build_for_entities(args.before_rr, args.before_exceptions, a[0], max_skew_seconds=args.max_skew_seconds)
        after = build_for_entities(args.after_rr, args.after_exceptions, b[0], max_skew_seconds=args.max_skew_seconds)
        report = compare(before, after, a[1], b[1], mode)
    except (OSError, ValueError) as e:
        ap.exit(2, f'filing comparison: {e}\n')
    if args.format == 'json':
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        write_csv(report, sys.stdout)


if __name__ == '__main__':
    main()
