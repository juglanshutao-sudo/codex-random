"""Refresh review facts without treating author completion as remote delivery."""
import datetime
import hashlib
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def refresh():
    path = BATCH / 'state.json'
    state = json.loads(path.read_text())
    final_count = 0
    report_count = 0
    current_findings = []
    for slot in state['slots']:
        number = int(slot['slot'][1:])
        if number <= 4:
            wanted = [f'docs/reviews/research-{role}-v3.json' for role in 'abc']
        else:
            role = 'ops' if number <= 8 else 'systems' if number <= 12 else 'creative'
            wanted = [f'docs/reviews/{role}-v3.json']
        final = []
        for relative in wanted:
            report_path = ROOT / slot['path'] / relative
            if not report_path.is_file():
                continue
            raw = report_path.read_bytes()
            report = json.loads(raw)
            reviewer_record = report['reviewer']
            reviewer = (reviewer_record.get('identity') if isinstance(reviewer_record, dict)
                        else reviewer_record)
            assert isinstance(reviewer, str) and reviewer != slot['owner'], slot['slot']
            assignment = {key: report.get(key) for key in
                          ('reviewer', 'role', 'verdict', 'reviewed_commit', 'reviewed_source_sha256')}
            assignment['reviewer'] = reviewer
            if isinstance(reviewer_record, dict):
                assignment['role'] = reviewer_record.get('role', assignment['role'])
            assignment.update(report=relative, phase='V3', report_sha256=hashlib.sha256(raw).hexdigest(),
                              findings=[{key: f.get(key) for key in ('id', 'severity', 'status')}
                                        for f in report.get('findings', [])])
            final.append(assignment)
            for finding in assignment['findings']:
                current_findings.append({'project': slot['slot'], 'reviewer': assignment['reviewer'],
                                         'report': relative, **finding})
        previous = [r for r in slot.get('review_assignments', []) if r.get('phase') != 'V3']
        for entry in previous:
            entry['historical'] = True
        slot['review_assignments'] = previous + final
        passed = len(final) == len(wanted) and all(r['verdict'] == 'pass' for r in final)
        assert len({r['reviewer'] for r in final}) == len(final), slot['slot']
        slot['final_review_gate'] = {'required_reports': len(wanted), 'available_reports': len(final),
                                    'status': 'pass' if passed else 'pending'}
        delivery = slot.get('remote_delivery') or {}
        slot['stage'] = ('delivered' if delivery.get('verified') else
                         'V3-final-independent-pass-awaiting-integration' if passed else
                         'V3-owner-frozen-final-independent-review-active')
        final_count += passed
        report_count += len(final)
    now = datetime.datetime.now(datetime.timezone.utc)
    state.update(final_reviews_passed=final_count, final_review_reports=report_count,
                 expected_final_review_reports=24, current_final_review_findings=current_findings,
                 v3_owner_complete_projects=16, snapshot_utc=now.isoformat(),
                 snapshot_user_timezone=now.astimezone(datetime.timezone(datetime.timedelta(hours=8))).isoformat())
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'final_pass': final_count, 'final_reports': report_count,
                      'delivered': state['completed_projects']}, ensure_ascii=False))


if __name__ == '__main__':
    refresh()
