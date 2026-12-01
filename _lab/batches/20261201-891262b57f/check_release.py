"""Validate this batch's traceability at the current checkout.

Use --complete for the final delivery gate. Human review determines scientific
validity, usability, and whether a finding is actually resolved.
"""
import argparse
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check(complete, remote_ref=None):
    problems = []
    projects = {}
    owners = set()
    for meta in sorted(ROOT.glob('*--891262b57f--p*/project.json')):
        data = json.loads(meta.read_text())
        slot = data['slot']
        if slot in projects or data['owner'] in owners:
            problems.append(f'{slot}: duplicate slot or owner')
        projects[slot] = data
        owners.add(data['owner'])
        if remote_ref:
            comparison = subprocess.run(['git','-C',str(ROOT),'diff','--quiet','HEAD',remote_ref,'--',data['path']])
            if comparison.returncode:
                problems.append(f'{slot}: remote project differs or reference is unavailable')
        if data['project_id'] != f'{HERE.name}-{slot}' or data['path'] != meta.parent.name:
            problems.append(f'{slot}: invalid identity')
        for name in ('review', 'demo', 'evidence'):
            relative = data.get(name)
            if relative:
                path = (meta.parent / relative).resolve()
                if not path.is_relative_to(meta.parent) or not path.exists():
                    problems.append(f'{slot}: missing {name} {relative}')
        if complete:
            for key in ('run','demo','evidence','review','validated_code'):
                if not data.get(key):
                    problems.append(f'{slot}: missing {key}')
            reviewers = data.get('independent_reviews', [])
            ids = {r['reviewer'] for r in reviewers}
            required = 3 if data['exploration'] else 1
            if len(ids) < required or data['owner'] in ids:
                problems.append(f'{slot}: incomplete independent review')
            for r in reviewers:
                if not (meta.parent/r['report']).is_file() or not r.get('verified_revision'):
                    problems.append(f'{slot}: missing review evidence')
            if data.get('status') != '研发与独立评审通过':
                problems.append(f'{slot}: status {data.get("status")}')
            ref = data.get('validated_code')
            if ref and subprocess.run(['git','-C',str(ROOT),'cat-file','-e',f'{ref}^{{commit}}'], capture_output=True).returncode:
                problems.append(f'{slot}: missing code revision {ref}')
    if sorted(projects) != [f'P{i:02d}' for i in range(1,17)]:
        problems.append('Missing project slots')
    if complete:
        if sum(p.get('research_qualified') is True for p in projects.values()) < 4:
            problems.append('Research quota below four')
        if sum(p.get('demand_qualified') is True for p in projects.values()) < 4:
            problems.append('Demand quota below four')
    return problems


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--complete', action='store_true')
    parser.add_argument('--remote-ref', help='also compare each source tree to a freshly fetched delivery reference')
    args = parser.parse_args()
    errors = check(args.complete, args.remote_ref)
    if errors:
        raise SystemExit('\n'.join(errors))
    print('Batch identity, paths and applicable evidence checks passed.')
