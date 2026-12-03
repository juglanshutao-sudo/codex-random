"""Run PFM-3 and its direction, roster and publisher controls through both public exports."""
import csv
import io
import json
import subprocess
import sys
import tempfile
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parents[1]
CASE = BASE / 'examples/audit'
CHILD = 'TEST0000000000000172'
SECOND = 'TEST0000000000000269'
PARENTS = ('TEST0000000000000366', 'TEST0000000000000463')
REVIEW = {'CONFLICT', 'AMBIGUOUS'}


def make_inputs(folder, side, state, change_scope):
    rr = ET.parse(CASE / (side + '-rr.xml'))
    ex = ET.parse(CASE / (side + '-repex.xml'))
    records = rr.getroot()[1]
    first = records[0]
    if state in ('MISSING', 'EXCEPTION', 'OUTSIDE'):
        records.remove(first)
    elif state == 'AMBIGUOUS':
        first.find('.//{*}EndNode/{*}NodeID').text = CHILD
    elif state == 'CONFLICT':
        second = deepcopy(first)
        end = second.find('.//{*}EndNode/{*}NodeID')
        end.text = next(p for p in PARENTS if p != end.text)
        records.append(second)
    if state == 'EXCEPTION':
        node = deepcopy(ET.parse(CASE / 'after-repex.xml').getroot()[1][0])
        node.find('{*}ExceptionCategory').text = 'DIRECT_ACCOUNTING_CONSOLIDATION_PARENT'
        ex.getroot()[1].append(node)
    args = []
    for kind, tree in [('rr', rr), ('exceptions', ex)]:
        root = tree.getroot()
        root[0].find('{*}RecordCount').text = str(len(root[1]))
        if change_scope:
            root[0].find('{*}FileContent').text = 'LOU_FULL_PUBLISHED'
            ET.SubElement(root[0], root.tag.split('}')[0] + '}Originator').text = PARENTS[0]
        path = folder / (side + '-' + kind + '.xml')
        tree.write(path)
        args.extend([f'--{side}-{kind}', str(path)])
    watch = folder / (side + '.txt')
    watch.write_text(SECOND + '\n' if state == 'OUTSIDE' else CHILD + '\n' + SECOND + '\n')
    return args + [f'--{side}-watchlist', str(watch)]


def check(old, new, event, scope=False):
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [sys.executable, '-B', BASE / 'compare_filings.py']
        cmd += make_inputs(Path(tmp), 'before', old, False)
        cmd += make_inputs(Path(tmp), 'after', new, scope)
        data = json.loads(subprocess.check_output(cmd + ['--format', 'json']))
        csv_rows = list(csv.DictReader(io.StringIO(subprocess.check_output(cmd, text=True))))
    row = next(r for r in data['rows'] if (r['child_lei'], r['role']) == (CHILD, 'direct'))
    csv_row = next(r for r in csv_rows if (r['child_lei'], r['role']) == (CHILD, 'direct'))
    expected = {'before': old, 'after': new}
    review = [k for k, status in expected.items() if status in REVIEW]
    missing = [k for k, status in expected.items() if status == 'MISSING']
    assert row['observation'] == csv_row['observation'] == event
    assert row['review_required'] == bool(review)
    assert row['review_sides'] == review and row['missing_sides'] == missing
    assert csv_row['review_required'] == str(bool(review))
    assert csv_row['review_sides'] == '|'.join(review) and csv_row['missing_sides'] == '|'.join(missing)
    summary = data['comparison']['review']
    assert summary['required_slots'] == int(bool(review))
    assert summary['comparable_review_slots'] == int(event == 'REVIEW_REQUIRED')
    assert data['comparison']['observations'].get('REVIEW_REQUIRED', 0) == int(event == 'REVIEW_REQUIRED')
    assert data['comparison']['comparable_slots'] == (0 if scope else 2 if 'OUTSIDE' in expected.values() else 4)
    refs = {}
    for side, status in expected.items():
        assert summary[side] == ({status: 1} if status in REVIEW else {})
        r = row[side]
        assert (r['status'] if r else 'OUTSIDE') == status
        assert csv_row[side + '_status'] == ('OUTSIDE_WATCHLIST' if r is None else status)
        if r is None:
            assert not csv_row[side + '_evidence_json']
            continue
        assert json.loads(csv_row[side + '_evidence_json']) == r['evidence']
        refs[side] = [f['ref'] for f in r['evidence']]
        if status == 'CONFLICT':
            last = 4 if side == 'before' else 3
            assert set(r['parent_ids']) == set(PARENTS)
            assert refs[side] == ['rr:RelationshipRecord[1]', f'rr:RelationshipRecord[{last}]']
        if status == 'AMBIGUOUS':
            assert 'SELF_PARENT' in r['evidence'][0]['flags']
        if status == 'MISSING':
            assert not r['evidence']
    return {'before': old, 'after': new, 'scope_changed': scope, 'observation': event,
            'review_sides': review, 'missing_sides': missing, 'evidence_refs': refs, 'review_summary': summary}


def audit():
    cases = [
        ('MISSING', 'CONFLICT', 'REVIEW_REQUIRED'), ('CONFLICT', 'MISSING', 'REVIEW_REQUIRED'),
        ('MISSING', 'AMBIGUOUS', 'REVIEW_REQUIRED'), ('AMBIGUOUS', 'MISSING', 'REVIEW_REQUIRED'),
        ('CONFLICT', 'AMBIGUOUS', 'REVIEW_REQUIRED'), ('AMBIGUOUS', 'CONFLICT', 'REVIEW_REQUIRED'),
        ('MISSING', 'REPORTED', 'EVIDENCE_FIRST_OBSERVED'), ('REPORTED', 'MISSING', 'EVIDENCE_ABSENT_AFTER'),
        ('MISSING', 'EXCEPTION', 'EVIDENCE_FIRST_OBSERVED'), ('EXCEPTION', 'MISSING', 'EVIDENCE_ABSENT_AFTER'),
        ('OUTSIDE', 'CONFLICT', 'WATCHLIST_ENTERED'), ('AMBIGUOUS', 'OUTSIDE', 'WATCHLIST_LEFT'),
        ('MISSING', 'CONFLICT', 'PUBLICATION_SCOPE_CHANGED', True),
        ('AMBIGUOUS', 'MISSING', 'PUBLICATION_SCOPE_CHANGED', True),
        ('OUTSIDE', 'CONFLICT', 'WATCHLIST_ENTERED', True),
    ]
    return {'verified_cli_cases': len(cases), 'exports_per_case': ['json', 'csv'],
            'cases': [check(*case) for case in cases]}


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
