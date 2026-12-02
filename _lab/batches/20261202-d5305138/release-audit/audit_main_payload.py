#!/usr/bin/env python3
"""Original-person final main-payload audit. Read-only Git; write only own audit."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BATCH = '_lab/batches/20261202-d5305138'
PAYLOAD = '9c3bd8e4f2113a1e67afa4ac925ce2868b3666e9'
CANDIDATE = 'd3ae4c63cac333ca867bbd665ac721d1cbe71f07'
BASE = '31c080f936c61f2dd4286a4b6b31b076bbd97f71'
FROZEN = '9b4a716eb7ad7a422ae7aee620482e94dfc4783e'
EXPECTED_TREE = '6accda65772f1f3ac5289a6739cbeb7b79969fa8'
RECEIPT = ROOT / BATCH / 'delivery/main-payload-readback.json'
EXPECTED_RECEIPT_SHA = '4778fec1042b697bec1da42d3725bc9778ae9c38d18324c208fc4d36cff55844'
FINAL = HERE / 'FINAL-9C3BD8.json'
assert not FINAL.exists(), 'Do not overwrite an already signed audit; create a new explicitly versioned audit if needed.'

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT,
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH='1'))

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def blob(commit, path):
    return git('show', commit + ':' + path)

def read(commit, path):
    return json.loads(blob(commit, path))

def local_json(path):
    return json.loads((HERE / path).read_bytes())

receipt_raw = RECEIPT.read_bytes()
assert sha(receipt_raw) == EXPECTED_RECEIPT_SHA
receipt = json.loads(receipt_raw)
assert receipt['schema'] == 'lab-main-readback-v1'
assert receipt['batch_id'] == '20261202-d5305138'
assert receipt['repository'] == 'juglanshutao-sudo/codex-random' and receipt['branch'] == 'main'
assert receipt['verified'] is True and receipt['pending_artifact_paths'] == 0
assert receipt['payload_commit'] == PAYLOAD and receipt['payload_tree'] == EXPECTED_TREE
assert receipt['audited_local_candidate'] == CANDIDATE
assert receipt['project_count'] == 16 and receipt['final_review_reports'] == 24

repository_observation = local_json('remote-final/repository-metadata.json')
assert repository_observation['result']['isError'] is False
repo = repository_observation['result']['structuredContent']
assert repo['repository_full_name'] == 'juglanshutao-sudo/codex-random' and repo['default_branch'] == 'main'
commit_observation = local_json('remote-final/commit-observation.json')
assert commit_observation['isError'] is False
assert commit_observation['result_excerpt']['sha'] == PAYLOAD

started = datetime.datetime.now(datetime.timezone.utc).isoformat()
remote = subprocess.run(['git', 'ls-remote', '--symref', 'origin', 'HEAD', 'refs/heads/main'],
                        cwd=ROOT, capture_output=True, check=False)
assert remote.returncode == 0, remote.stderr.decode()
lines = remote.stdout.decode().splitlines()
assert 'ref: refs/heads/main\tHEAD' in lines
refs = {p[1]: p[0] for line in lines if not line.startswith('ref: ') for p in [line.split('\t')]}
observed_main = refs['refs/heads/main']
assert refs['HEAD'] == observed_main
git('merge-base', '--is-ancestor', PAYLOAD, observed_main)
git('merge-base', '--is-ancestor', BASE, PAYLOAD)
git('merge-base', '--is-ancestor', PAYLOAD, receipt['observed_ref_commit'])
raw_commit = git('cat-file', 'commit', PAYLOAD)
assert hashlib.sha1(b'commit ' + str(len(raw_commit)).encode() + b'\0' + raw_commit).hexdigest() == PAYLOAD
actual_tree = git('rev-parse', PAYLOAD + '^{tree}').decode().strip()
assert actual_tree == EXPECTED_TREE == git('rev-parse', CANDIDATE + '^{tree}').decode().strip()
raw_tree = git('cat-file', 'tree', EXPECTED_TREE)
assert hashlib.sha1(b'tree ' + str(len(raw_tree)).encode() + b'\0' + raw_tree).hexdigest() == EXPECTED_TREE
assert git('diff', '--name-only', PAYLOAD, CANDIDATE) == b''
recursive = git('ls-tree', '-r', '-z', PAYLOAD)
assert sha(recursive) == receipt['recursive_ls_tree_sha256']

selected = read(PAYLOAD, BATCH + '/selected.json')
assert len(selected) == 16 and len({r['owner'] for r in selected}) == 16
owned = [r['path'] for r in selected] + [BATCH]
own_trees = []
for path in owned:
    p = git('rev-parse', PAYLOAD + ':' + path).decode().strip()
    assert p == git('rev-parse', FROZEN + ':' + path).decode().strip()
    assert p == git('rev-parse', receipt['complete_source_remote_commit'] + ':' + path).decode().strip()
    # Concurrent unrelated main commits are acceptable only if this batch is unchanged.
    assert p == git('rev-parse', observed_main + ':' + path).decode().strip()
    own_trees.append({'path': path, 'tree': p, 'matches_frozen_complete_source_and_observed_main': True})

default_files = []
for index in [0, 1]:
    observation = local_json(f'remote-final/default-file-{index}.json')
    assert 'ref' not in observation['input']
    assert observation['result']['isError'] is False
    result = observation['result']['structuredContent']
    assert result['encoding'] == 'utf-8'
    path = observation['input']['path']
    raw = result['content'].encode()
    assert raw == blob(PAYLOAD, path)
    assert result['sha'] == git('rev-parse', PAYLOAD + ':' + path).decode().strip()
    default_files.append({'path': path, 'git_blob': result['sha'], 'sha256': sha(raw),
                          'bytes': len(raw), 'ref_omitted_default_branch': True})

source_records = {x['project']: x for x in local_json('preflight-cb1977/source-manifests.json')}
project_results = []
closed = []
all_reports = []
for r in selected:
    meta = read(PAYLOAD, r['path'] + '/project.json')
    current = meta['current_review']
    required = 3 if r['research'] else 1
    assert current['status'] == 'pass' and current['completed_independent_reviewers'] == required
    assert len({a['reviewer'] for a in current['reports']}) == required
    assert meta['delivery']['delivered'] is False
    assert meta['source_binding']['canonical_sha256'] == source_records[r['path']]['source_sha256']
    for listed in current['reports']:
        raw = blob(PAYLOAD, r['path'] + '/' + listed['report'])
        report = json.loads(raw)
        assert sha(raw) == listed['report_sha256']
        identity = report['reviewer']
        if isinstance(identity, dict):
            identity = identity['identity']
        assert identity == listed['reviewer'] and identity != r['owner']
        assert report['verdict'] == listed['verdict'] == 'pass'
        assert report['reviewed_source_sha256'] == source_records[r['path']]['source_sha256']
        for f in report.get('findings', []):
            if f.get('severity', '').lower() in ['critical', 'important', 'minor']:
                assert f.get('status') == 'closed', f
                closed.append({'slot': r['slot'], 'id': f.get('id', f.get('finding_id')),
                               'severity': f['severity'], 'status': f['status'], 'reviewer': identity})
        all_reports.append({'slot': r['slot'], 'path': r['path'] + '/' + listed['report'],
                            'sha256': sha(raw), 'reviewer': identity, 'verdict': 'pass',
                            'canonical_source_sha256': report['reviewed_source_sha256']})
    project_results.append({'slot': r['slot'], 'path': r['path'], 'owner': r['owner'],
                            'required_reviews': required, 'passed_reviews': required,
                            'canonical_source_sha256': source_records[r['path']]['source_sha256'],
                            'production_files': len(source_records[r['path']]['files'])})
assert len(all_reports) == 24
assert sum(f['severity'].lower() == 'important' for f in closed) == 6
assert sum(f['severity'].lower() == 'minor' for f in closed) == 3
assert sum(r['research'] for r in selected) == 4
assert sum(r['category'] == 'C' for r in selected) == 4
assert sum(r['production_files'] for r in project_results) == 3406

integration = local_json('integration-d3ae4c/audit.json')
assert integration['candidate_commit'] == CANDIDATE and integration['verdict'] == 'preintegration_candidate_pass'
assert integration['all_previous_rows_and_keywords_unchanged'] is True
assert integration['base_catalog_entries'] == 1167 and integration['candidate_catalog_entries'] == 1183
assert integration['base_keyword_entries'] == 417
assert all(v['original_builder_check_exit_code'] == 0 for v in integration['catalog_checks'].values())
state = read(PAYLOAD, BATCH + '/state.json')
assert state['completed_projects'] == 0 and state['final_reviews_passed'] == 16 and state['final_review_reports'] == 24
transfer_paths = [row.split(b'\t', 1)[1].decode() for row in recursive.split(b'\0') if row and row.split(b'\t', 1)[1].decode().startswith(BATCH + '/transfers/')]
assert len(transfer_paths) == 40 and all(path.endswith('.json') for path in transfer_paths)

remote_observation = {'schema': 'lab-auditor-native-ref-observation-v1', 'auditor': '/root/release_audit',
    'started_at_utc': started, 'finished_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'command': ['git', 'ls-remote', '--symref', 'origin', 'HEAD', 'refs/heads/main'],
    'exit_code': remote.returncode, 'stdout': remote.stdout.decode(), 'stderr': remote.stderr.decode(),
    'default_branch': 'main', 'observed_ref_commit': observed_main,
    'payload_is_observed_main_or_ancestor': True}
(HERE / 'remote-final/ls-remote.json').write_text(json.dumps(remote_observation, ensure_ascii=False, indent=2) + '\n')
(HERE / 'remote-final/payload.commit.txt').write_bytes(raw_commit)

evidence = ['PREINTEGRATION-684161.md', 'CANDIDATE-D3AE4C.md', 'integration-d3ae4c/audit.json',
            'integration-d3ae4c/gallery-status.json', 'preintegration-684161/audit.json',
            'preintegration-684161/last-review.json', 'preintegration-684161/p13-raw-structure.json',
            'remote-final/repository-metadata.json', 'remote-final/commit-observation.json',
            'remote-final/default-file-0.json', 'remote-final/default-file-1.json',
            'remote-final/ls-remote.json', 'remote-final/payload.commit.txt']
result = {'schema': 'lab-final-delivery-audit-v1', 'batch_id': '20261202-d5305138',
    'auditor': '/root/release_audit', 'implementation_participation': False, 'verdict': 'pass',
    'payload_commit': PAYLOAD, 'payload_tree': EXPECTED_TREE,
    'readback_receipt_sha256': EXPECTED_RECEIPT_SHA,
    'readback_receipt_path': str(RECEIPT.relative_to(ROOT)),
    'checked_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'project_count': 16, 'final_review_reports': 24, 'open_critical_important': [],
    'repository': 'juglanshutao-sudo/codex-random', 'default_branch': 'main',
    'observed_ref_commit': observed_main, 'original_auditor_remote_readback': True,
    'recursive_ls_tree_sha256': sha(recursive),
    'recursive_ls_tree_definition': 'sha256 of exact git ls-tree -r -z <payload_commit> bytes',
    'recursive_file_count': len(recursive.split(b'\0')) - 1,
    'audited_candidate': CANDIDATE, 'whole_root_tree_identical_to_audited_candidate': True,
    'main_base_preserved': BASE, 'complete_owned_subtrees': own_trees,
    'default_branch_file_readbacks': default_files,
    'projects': project_results, 'final_reports': all_reports, 'closed_findings': closed,
    'source_production_files': 3406, 'source_production_bytes': 290555592,
    'research_projects': 4, 'research_reviews_per_project': 3,
    'verified_demand_minimum': 4, 'demand_basis_projects': ['P05', 'P06', 'P07', 'P08'],
    'references_per_project_minimum': 3,
    'catalog': {'preserved_records': 1167, 'preserved_keyword_records': 417, 'new_records': 16,
                'total_records': 1183, 'original_builder_both_checks_exit_zero': True,
                'previous_root_readme_bytes_preserved': 11152, 'new_root_readme_links': 1},
    'RA-M001': {'status': 'closed', 'original_closer': '/root/release_audit'},
    'pending_artifact_paths': [], 'temporary_transfer_payloads_at_own_transfer_paths': 0,
    'delivery_fact_recording': {'payload_metadata_delivered': False, 'payload_completed_projects': 0,
        'next_step': 'Root may now record the actual main payload and this original-auditor pass in metadata/state/registration, publish that bookkeeping, and read it back. This report does not assert those future writes already happened.',
        'bookkeeping_commit': None},
    'limitations': [
        'No claim of new full scientific reruns after immutable production equivalence was established.',
        'Creative reviewer PTY, numerical, full-film decode, and print-image claims retain their original scopes; this auditor inspected their fixed evidence and performed the separately recorded entry/payload/visual spot checks.',
        'No independent export of the complete historical platform scheduling log; actual earlier tool history and scoped owner/reviewer reports remain the source for historical dispatch. A current list_agents observation had root, release_audit, release_records, finalizer_review active, matching the four-slot limit.',
        'GitHub fetch_commit exposes a partial file-diff listing; it is used only for remote commit identity. Completeness comes from exact full Git tree identity and the actual observed default-branch ref.'
    ],
    'evidence_sha256': {p: sha((HERE / p).read_bytes()) for p in evidence}}
FINAL.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: result[k] for k in ['schema', 'verdict', 'payload_commit', 'payload_tree',
    'observed_ref_commit', 'readback_receipt_sha256', 'project_count', 'final_review_reports',
    'open_critical_important', 'recursive_file_count']}, ensure_ascii=False, indent=2))
print('final_audit_sha256', sha(FINAL.read_bytes()))
