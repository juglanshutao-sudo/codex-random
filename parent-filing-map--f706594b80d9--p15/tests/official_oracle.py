"""Independent native XPath queries on GLEIF's published XML examples (requires lxml)."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from lxml import etree

BASE = Path(__file__).resolve().parents[1]
SAMPLES = BASE / 'examples/official'
NS = {k: f'http://www.gleif.org/data/schema/{k}/2016' for k in ('rr', 'repex')}


def expected_rows():
    provenance = json.loads((SAMPLES / 'provenance.json').read_text())
    for name, digest in provenance['members'].items():
        assert hashlib.sha256((SAMPLES / Path(name).name).read_bytes()).hexdigest() == digest
    rr = etree.parse(str(SAMPLES / 'GoldenCopy_rr.xml'))
    ex = etree.parse(str(SAMPLES / 'GoldenCopy_repex.xml'))
    result = []
    for lei in (BASE / 'examples/watchlist.txt').read_text().splitlines():
        for role, kind in [('direct', 'DIRECTLY'), ('ultimate', 'ULTIMATELY')]:
            parents = rr.xpath(
                '/rr:RelationshipData/rr:RelationshipRecords/rr:RelationshipRecord'
                '[rr:Registration/rr:RegistrationStatus="PUBLISHED"]/rr:Relationship'
                '[rr:RelationshipType=$kind and rr:StartNode/rr:NodeID=$lei and rr:RelationshipStatus="ACTIVE"]'
                '/rr:EndNode/rr:NodeID/text()', namespaces=NS, lei=lei, kind=f'IS_{kind}_CONSOLIDATED_BY')
            reasons = ex.xpath(
                '/repex:ReportingExceptionData/repex:ReportingExceptions/repex:Exception'
                '[repex:LEI=$lei and repex:ExceptionCategory=$role]/repex:ExceptionReason/text()',
                namespaces=NS, lei=lei, role=f'{role.upper()}_ACCOUNTING_CONSOLIDATION_PARENT')
            assert not (parents and reasons) and len(parents) <= 1
            state = 'REPORTED' if parents else 'EXCEPTION' if reasons else 'MISSING'
            result.append((lei, role, state, parents, reasons))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', nargs='?', type=Path, help='Also check the delivered JSON table row by row')
    args = parser.parse_args()
    expected = expected_rows()
    assert Counter(r[2] for r in expected) == {'REPORTED': 2, 'EXCEPTION': 12, 'MISSING': 8}
    if args.report:
        actual = json.loads(args.report.read_text())['rows']
        assert [(r['child_lei'], r['role'], r['status'], r['parent_ids'], r['exception_reasons']) for r in actual] == expected
    print(json.dumps({'verified_members': 3, 'xpath_rows': expected, 'matched_report': bool(args.report)}, indent=2))
