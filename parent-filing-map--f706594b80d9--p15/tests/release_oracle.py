"""Check the two delivered comparisons against independent XPath on six original XML files."""
import hashlib
import json
from collections import Counter
from pathlib import Path

from lxml import etree

BASE = Path(__file__).resolve().parents[1]
INPUT = BASE / 'examples/releases'
NS = {k: f'http://www.gleif.org/data/schema/{k}/2016' for k in ('rr', 'repex')}
NS['lei'] = 'http://www.gleif.org/data/schema/leidata/2016'


def records(period):
    folder = INPUT / period
    manifest = json.loads((INPUT / 'provenance.json').read_text())[period]
    for name, member in manifest['members'].items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == member['sha256']
    rr = etree.parse(str(folder / 'rr.xml'))
    ex = etree.parse(str(folder / 'repex.xml'))
    lei = etree.parse(str(folder / 'lei.xml'))
    roster = lei.xpath('/lei:LEIData/lei:LEIRecords/lei:LEIRecord/lei:LEI/text()', namespaces=NS)
    assert roster == (folder / 'watchlist.txt').read_text().splitlines()
    return set(roster), rr, ex


def lookup(rr, ex, child, role):
    kind = 'IS_DIRECTLY_CONSOLIDATED_BY' if role == 'direct' else 'IS_ULTIMATELY_CONSOLIDATED_BY'
    parents = rr.xpath('/rr:RelationshipData/rr:RelationshipRecords/rr:RelationshipRecord'
                       '[rr:Relationship/rr:StartNode/rr:NodeID=$child and rr:Relationship/rr:RelationshipType=$kind]',
                       namespaces=NS, child=child, kind=kind)
    exc = ex.xpath('/repex:ReportingExceptionData/repex:ReportingExceptions/repex:Exception'
                   '[repex:LEI=$child and repex:ExceptionCategory=$role]', namespaces=NS, child=child,
                   role=role.upper() + '_ACCOUNTING_CONSOLIDATION_PARENT')
    assert len(parents) + len(exc) <= 1  # property of these samples; not a general property of the CDF.
    if parents:
        rec = parents[0]
        assert rec.xpath('string(rr:Registration/rr:RegistrationStatus)', namespaces=NS) == 'PUBLISHED'
        assert rec.xpath('string(rr:Relationship/rr:RelationshipStatus)', namespaces=NS) == 'ACTIVE'
        parent = rec.xpath('string(rr:Relationship/rr:EndNode/rr:NodeID)', namespaces=NS)
        pos = 1 + int(rec.xpath('count(preceding-sibling::rr:RelationshipRecord)', namespaces=NS))
        return 'REPORTED', [parent], [], [f'rr:RelationshipRecord[{pos}]']
    if exc:
        reasons = exc[0].xpath('repex:ExceptionReason/text()', namespaces=NS)
        pos = 1 + int(exc[0].xpath('count(preceding-sibling::repex:Exception)', namespaces=NS))
        return 'EXCEPTION', [], sorted(reasons), [f'repex:Exception[{pos}]']
    return 'MISSING', [], [], []


def audit():
    old = records('2021-11-18')
    new = records('2022-02-09')
    ids = old[0] | new[0]
    assert not old[0] & new[0]
    assert sorted(ids) == (INPUT / 'fixed-watchlist.txt').read_text().splitlines()
    result = {'verified_xml_members': 6, 'before_entities': len(old[0]), 'after_entities': len(new[0]),
              'common_entities': 0, 'comparisons': {}}
    for mode in ('fixed', 'release-rosters'):
        report = json.loads((BASE / 'demo' / f'changes-{mode}.json').read_text())
        rows = {(r['child_lei'], r['role']): r for r in report['rows']}
        assert len(rows) == len(report['rows']) == 2 * len(ids)
        pair_status = {'before': Counter(), 'after': Counter()}
        observations = Counter()
        for child in sorted(ids):
            for role in ('direct', 'ultimate'):
                row = rows[child, role]
                expected = []
                for side, (members, rr, ex) in [('before', old), ('after', new)]:
                    actual = row[side]
                    if mode == 'release-rosters' and child not in members:
                        assert actual is None
                        expected.append('OUTSIDE_WATCHLIST')
                        continue
                    val = lookup(rr, ex, child, role)
                    assert (actual['status'], actual['parent_ids'], actual['exception_reasons'],
                            [f['ref'] for f in actual['evidence']]) == val
                    expected.append(val[0])
                    pair_status[side][val[0]] += 1
                if 'OUTSIDE_WATCHLIST' in expected:
                    label = 'WATCHLIST_ENTERED' if expected[0] == 'OUTSIDE_WATCHLIST' else 'WATCHLIST_LEFT'
                elif expected == ['MISSING', 'MISSING']:
                    label = 'NO_EVIDENCE_BOTH'
                elif expected[0] == 'MISSING':
                    label = 'EVIDENCE_FIRST_OBSERVED'
                else:
                    assert expected[1] == 'MISSING'
                    label = 'EVIDENCE_ABSENT_AFTER'
                assert row['observation'] == label
                observations[label] += 1
        assert dict(observations) == report['comparison']['observations']
        result['comparisons'][mode] = {'verified_union_rows': len(rows), 'period_counts': pair_status,
                                       'observation_counts': observations}
    return result


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
