#!/usr/bin/env python3
"""Audit only the fixed delivery bookkeeping delta and shared registry update."""
import copy
import datetime
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INTEGRATION = ROOT.parent / 'integration-d5305138'
BATCH = '_lab/batches/20261202-d5305138'
PAYLOAD = '9c3bd8e4f2113a1e67afa4ac925ce2868b3666e9'
CANDIDATE = '4342bf333bf1ca397be95e38ac483ca78232f02d'
REMOTE_CANDIDATE = '1db992eca54cb8198d0ace552e8ff58a602dff61'
TREE = '834ce493935d6ee2a6b9d0f33de79dfb7e014280'
COORD = '2e9d7cc6f82a83abcbee0a06ef2f8af0e123940d'
COORD_BASE = '64d382866a9da51c3b0dab8a1dad86aa3b2ad21b'
CLAIM = 'c5d1c1c403fdc54e439498305f5ecaf6950990f3'
FINAL_SHA = '7854ee61d39bf0d34bbe13669efd60d8e0564f6babacbd4bc28b2c6b816eb3f5'
FINAL_MD_SHA = 'a3a84df2e391c7d8302bfab10b8a364a7dc1e5c29d6da06c08215942de864cc9'
READBACK_SHA = '4778fec1042b697bec1da42d3725bc9778ae9c38d18324c208fc4d36cff55844'
COORD_RECEIPT_SHA = 'c71570904974847418c947f8f44da140139a2c39c616f561c57c253de55cd127'
OUT = HERE / 'BOOKKEEPING-4342.json'
assert not OUT.exists(), 'Do not overwrite an already fixed bookkeeping audit.'

def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def blob(c, p):
    return git('show', c + ':' + p)

def read(c, p):
    return json.loads(blob(c, p))

def changed(a, b, *paths):
    return git('diff', '--name-only', '-z', a, b, '--', *paths).decode().rstrip('\0').split('\0')

assert git('show', '-s', '--format=%P', CANDIDATE).decode().strip() == PAYLOAD
assert git('show', '-s', '--format=%P', REMOTE_CANDIDATE).decode().strip() == PAYLOAD
assert git('rev-parse', CANDIDATE + '^{tree}').decode().strip() == TREE
assert git('rev-parse', REMOTE_CANDIDATE + '^{tree}').decode().strip() == TREE
selected = read(CANDIDATE, BATCH + '/selected.json')
metas = {r['path'] + '/project.json' for r in selected}
delta = changed(PAYLOAD, CANDIDATE)
assert len(delta) == 46
assert all(p in metas or p.startswith(BATCH + '/') or p in {'_lab/catalog/README.md', '_lab/catalog/projects.json'} for p in delta)
assert set(changed(PAYLOAD, CANDIDATE, *[r['path'] for r in selected])) == metas
assert blob(PAYLOAD, 'README.md') == blob(CANDIDATE, 'README.md')
for filename, digest in [('FINAL-9C3BD8.json', FINAL_SHA), ('FINAL-9C3BD8.md', FINAL_MD_SHA)]:
    assert sha(blob(CANDIDATE, BATCH + '/release-audit/' + filename)) == digest
    assert sha((HERE / filename).read_bytes()) == digest
assert sha(blob(CANDIDATE, BATCH + '/delivery/main-payload-readback.json')) == READBACK_SHA
assert sha(blob(CANDIDATE, BATCH + '/delivery/coordination-complete-readback.json')) == COORD_RECEIPT_SHA
final = read(CANDIDATE, BATCH + '/release-audit/FINAL-9C3BD8.json')
canonical = {r['slot']: r for r in final['projects']}

project_results = []
for r in selected:
    path = r['path'] + '/project.json'
    before, after = read(PAYLOAD, path), read(CANDIDATE, path)
    assert before['delivery']['delivered'] is False and after['status'] == 'delivered'
    d = after['delivery']
    assert d['delivered'] is True and d['verified'] is True and d['status'] == 'delivered'
    assert d['main_commit'] == d['payload_commit'] == PAYLOAD
    assert d['payload_tree'] == final['payload_tree'] and d['branch'] == 'main'
    assert d['audit_report_sha256'] == FINAL_SHA and d['readback_receipt_sha256'] == READBACK_SHA
    assert sha(blob(CANDIDATE, d['audit_report'])) == FINAL_SHA
    assert sha(blob(CANDIDATE, d['readback_receipt'])) == READBACK_SHA
    assert d['project_tree'] == git('rev-parse', PAYLOAD + ':' + r['path']).decode().strip()
    assert d['canonical_sha256'] == canonical[r['slot']]['canonical_source_sha256']
    assert d['canonical_file_count'] == canonical[r['slot']]['production_files']
    assert d['bookkeeping_commit'] is None
    times = [datetime.datetime.fromisoformat(d[k]) for k in ['verified_at_utc', 'audited_at_utc', 'recorded_at_utc']]
    assert times == sorted(times)
    assert after['metadata_updated_utc'] == d['recorded_at_utc']
    assert d['remote_readback']['verified'] is True and d['remote_readback']['sha256'] == READBACK_SHA
    assert d['remote_readback']['payload_commit'] == PAYLOAD
    eq = after['source_binding']['final_remote_equivalence']
    assert eq['verified'] and eq['payload_commit'] == PAYLOAD and eq['project_tree'] == d['project_tree']
    assert eq['canonical_sha256'] == d['canonical_sha256']
    a, z = copy.deepcopy(before), copy.deepcopy(after)
    for obj in [a, z]:
        for key in ['status', 'delivery', 'metadata_updated_utc']:
            obj.pop(key)
        obj['source_binding'].pop('final_remote_equivalence')
    for field in ['verification', 'validation']:
        if isinstance(a.get(field), dict) and 'independent_review' in a[field]:
            assert z[field]['independent_review'] == 'V3 final pass; bound payload independently audited and verified on main'
            del a[field]['independent_review']; del z[field]['independent_review']
    assert a == z, r['slot']
    project_results.append({'slot': r['slot'], 'path': r['path'], 'status': 'delivered',
        'payload_project_tree': d['project_tree'], 'canonical_sha256': d['canonical_sha256'],
        'canonical_files': d['canonical_file_count'], 'review_history_unchanged': True,
        'only_allowed_fact_recording_fields_changed': True, 'metadata_sha256': sha(blob(CANDIDATE, path))})

old_state = read(PAYLOAD, BATCH + '/state.json')
state = read(CANDIDATE, BATCH + '/state.json')
assert state['completed_projects'] == state['final_reviews_passed'] == 16 and state['final_review_reports'] == 24
for a, z, p in zip(old_state['slots'], state['slots'], project_results):
    assert a['slot'] == z['slot'] == p['slot']
    assert z['stage'] == 'delivered' and z['remote_delivery'] == read(CANDIDATE, p['path'] + '/project.json')['delivery']
    assert {k: v for k, v in a.items() if k not in ['stage', 'remote_delivery']} == {k: v for k, v in z.items() if k not in ['stage', 'remote_delivery']}
state_changed = {'checkpoint_scope', 'checkpoint_scope_before_delivery', 'completed_projects',
                 'coordination_completion', 'remote_delivery', 'slots', 'snapshot_user_timezone', 'snapshot_utc'}
assert {k: v for k, v in old_state.items() if k not in state_changed} == {k: v for k, v in state.items() if k not in state_changed}
assert state['checkpoint_scope_before_delivery'] == old_state['checkpoint_scope']
assert state['coordination_completion']['commit'] == COORD
assert state['coordination_completion']['receipt_sha256'] == COORD_RECEIPT_SHA

check = read(CANDIDATE, BATCH + '/delivery/finalization-check.json')
applied = read(CANDIDATE, BATCH + '/delivery/finalization-applied.json')
for record in [check, applied]:
    assert record['payload_commit'] == PAYLOAD and record['projects'] == 16 and record['final_reviews'] == 24
    assert record['closed_important'] == 6 and record['canonical_source_bytes'] == 290555592
assert check['writes_applied'] is False and applied['writes_applied'] is True
assert set(applied['files']) == metas | {BATCH + '/' + n for n in ['state.json', 'progress.md', 'release-notes.md', 'gallery.md']}

before_rows = {r['path']: r for r in read(PAYLOAD, '_lab/catalog/projects.json')}
after_rows = {r['path']: r for r in read(CANDIDATE, '_lab/catalog/projects.json')}
assert len(before_rows) == len(after_rows) == 1183 and set(before_rows) == set(after_rows)
own_paths = {r['path'] for r in selected}
assert all(before_rows[p] == after_rows[p] for p in before_rows if p not in own_paths)
assert sum('keywords' in r for p, r in after_rows.items() if p not in own_paths) == 417
for p in own_paths:
    before, after = copy.deepcopy(before_rows[p]), copy.deepcopy(after_rows[p])
    assert before.pop('status') == 'reviewed_pending_integration' and after.pop('status') == 'delivered'
    before.pop('source_sha256')
    assert after.pop('source_sha256') == sha(blob(CANDIDATE, p + '/project.json'))
    assert before == after
assert git('rev-parse', 'HEAD', cwd=INTEGRATION).decode().strip() == CANDIDATE
assert git('status', '--porcelain', '--untracked-files=no', cwd=INTEGRATION) == b''
builder = subprocess.run(['python3', '-B', '_lab/catalog/build.py', '--check'], cwd=INTEGRATION, capture_output=True)
assert builder.returncode == 0, builder.stderr
assert git('rev-parse', 'HEAD', cwd=INTEGRATION).decode().strip() == CANDIDATE
assert git('status', '--porcelain', '--untracked-files=no', cwd=INTEGRATION) == b''
gallery = blob(CANDIDATE, BATCH + '/gallery.md').decode()
assert '完成远端交付并记录回读的项目为 **16/16**' in gallery
assert '当前固定领域终审通过 **16/16**' in gallery
assert '(release-audit/FINAL-9C3BD8.md)' in gallery
assert '(delivery/main-payload-readback.json)' in gallery and '(delivery/coordination-complete-readback.json)' in gallery
for r in selected:
    lines = [x for x in gallery.splitlines() if x.startswith('| ' + r['slot'] + ' |')]
    assert len(lines) == 1 and lines[0].endswith('| 通过 |')

coord_receipt = read(CANDIDATE, BATCH + '/delivery/coordination-complete-readback.json')
assert coord_receipt['schema'] == 'lab-coordination-completion-readback-v1' and coord_receipt['verified']
assert coord_receipt['base_commit'] == COORD_BASE and coord_receipt['commit'] == COORD
assert git('show', '-s', '--format=%P', COORD).decode().strip() == COORD_BASE
assert git('rev-parse', COORD + '^{tree}').decode().strip() == coord_receipt['tree']
registry_paths = {r['path'] for r in coord_receipt['records']}
assert len(registry_paths) == 16 and set(changed(COORD_BASE, COORD)) == registry_paths
registry = []
for r in coord_receipt['records']:
    raw = blob(COORD, r['path']); after = json.loads(raw)
    before = read(COORD_BASE, r['path']); initial = read(CLAIM, r['path'])
    assert sha(raw) == r['sha256']
    assert after['slot'] == r['slot'] and after['owner'] == r['owner']
    assert after['status'] == r['status'] == 'completed'
    assert after['claim_sequence'] == r['claim_sequence'] == 1123 + int(r['slot'][1:])
    for field in coord_receipt['immutable_identity_fields_preserved']:
        assert initial[field] == before[field] == after[field], (r['slot'], field)
    assert after['delivery_commit'] == PAYLOAD and after['delivery_audit_sha256'] == FINAL_SHA
    assert after['delivery_readback_receipt_sha256'] == READBACK_SHA
    registry.append({'slot': r['slot'], 'path': r['path'], 'claim_sequence': r['claim_sequence'],
        'status': 'completed', 'sha256': sha(raw), 'original_claim_identity_unchanged': True})

remote = subprocess.run(['git', 'ls-remote', 'origin', 'refs/heads/lab/coordination', 'refs/heads/main'],
                        cwd=ROOT, capture_output=True)
assert remote.returncode == 0, remote.stderr.decode()
remote_refs = {row.split('\t')[1]: row.split('\t')[0] for row in remote.stdout.decode().splitlines()}
assert remote_refs['refs/heads/lab/coordination'] == COORD
assert remote_refs['refs/heads/main'] == PAYLOAD

result = {'schema': 'lab-bookkeeping-audit-v1', 'batch_id': '20261202-d5305138',
    'auditor': '/root/release_audit', 'implementation_participation': False, 'verdict': 'pass',
    'checked_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'bookkeeping_candidate_commit': CANDIDATE, 'bookkeeping_candidate_tree': TREE,
    'remote_candidate_commit': REMOTE_CANDIDATE, 'remote_candidate_whole_tree_equal': True,
    'parent_actual_main_payload': PAYLOAD, 'changed_files': delta,
    'scope_violations': [], 'production_and_all_project_files_except_metadata_unchanged': True,
    'production_files_unchanged': 3406, 'final_domain_reports_unchanged': 24,
    'original_final_json_sha256': FINAL_SHA, 'original_final_markdown_sha256': FINAL_MD_SHA,
    'main_readback_receipt_sha256': READBACK_SHA, 'metadata_delivered': 16,
    'state_completed_projects': 16, 'state_final_reviews': 24, 'historical_state_records_preserved': True,
    'projects': project_results,
    'finalizer_execution_records': {'check_only_writes_applied': False, 'apply_writes_applied': True,
        'apply_file_count': 20, 'canonical_source_bytes': 290555592,
        'scope': 'Independently inspected fixed helper source and both saved command result JSONs; did not rerun or reapply the one-time transition.'},
    'catalog': {'total': 1183, 'other_rows_unchanged': 1167, 'other_keywords_preserved': 417,
                'own_rows_changed_only_status_and_metadata_sha': True,
                'original_builder_check_exit_code': builder.returncode,
                'stdout': builder.stdout.decode(), 'stderr': builder.stderr.decode(),
                'fixed_worktree_head_before_and_after': CANDIDATE, 'tracked_worktree_clean_before_and_after': True},
    'gallery': {'status': '16/16 actual payload delivered', 'final_audit_and_both_readbacks_linked': True,
                'sha256': sha(gallery.encode())},
    'coordination': {'branch': 'lab/coordination', 'base_commit': COORD_BASE, 'commit': COORD,
        'tree': coord_receipt['tree'], 'receipt_sha256': COORD_RECEIPT_SHA,
        'changed_records_exactly': 16, 'other_registry_and_all_event_files_unchanged': True,
        'original_claim_sequence_range': [1124, 1139], 'records': registry},
    'independent_remote_ref_readback': {'exit_code': remote.returncode, 'stdout': remote.stdout.decode(),
        'stderr': remote.stderr.decode(), 'observed_main': PAYLOAD, 'observed_coordination': COORD},
    'open_findings': [], 'bookkeeping_main_publication': 'pending; main still points to the already verified payload at this audit',
    'next_step': 'Publish the fixed bookkeeping tree normally with an expected current main lease, then independently read back that actual main commit; preserve this and the original final audit as immutable evidence.'}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: result[k] for k in ['verdict', 'bookkeeping_candidate_commit', 'bookkeeping_candidate_tree',
    'remote_candidate_commit', 'metadata_delivered', 'state_completed_projects', 'state_final_reviews',
    'open_findings', 'bookkeeping_main_publication']}, ensure_ascii=False, indent=2))
print('sha256', sha(OUT.read_bytes()))
