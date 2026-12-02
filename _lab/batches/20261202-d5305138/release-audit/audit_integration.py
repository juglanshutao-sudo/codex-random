#!/usr/bin/env python3
"""Verify fixed latest-main baseline and integration tree without Git mutations."""
import collections
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = '31c080f936c61f2dd4286a4b6b31b076bbd97f71'
CANDIDATE = 'd3ae4c63cac333ca867bbd665ac721d1cbe71f07'
FROZEN = '9b4a716eb7ad7a422ae7aee620482e94dfc4783e'
OLDER_BASE = '51013d63d9a10313c2ca5e61b091edcf8c270308'
BATCH = '_lab/batches/20261202-d5305138'
OUT = HERE / 'integration-d3ae4c'
OUT.mkdir(exist_ok=True)

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def blob(commit, path):
    return git('show', commit + ':' + path)

def read(commit, path):
    return json.loads(blob(commit, path))

def tree(commit):
    raw = git('ls-tree', '-r', '-z', commit)
    rows = {}
    for entry in raw.split(b'\0'):
        if entry:
            head, path = entry.split(b'\t')
            mode, kind, oid = head.decode().split()
            rows[path.decode()] = {'mode': mode, 'kind': kind, 'git_oid': oid}
    return rows, sha(raw)

trees = {}
tree_digests = {}
for commit in [BASE, CANDIDATE, FROZEN]:
    trees[commit], tree_digests[commit] = tree(commit)
base_tree, candidate_tree, frozen_tree = [trees[c] for c in [BASE, CANDIDATE, FROZEN]]
selected = read(FROZEN, BATCH + '/selected.json')
own_roots = [r['path'] for r in selected] + [BATCH]
shared = {'README.md', '_lab/catalog/README.md', '_lab/catalog/projects.json'}

def owned(path):
    return any(path.startswith(p + '/') for p in own_roots)

assert git('show', '-s', '--format=%P', CANDIDATE).decode().strip() == BASE
assert not any(owned(p) for p in base_tree)
changed = [p for p in sorted(set(base_tree) | set(candidate_tree)) if base_tree.get(p) != candidate_tree.get(p)]
outside = [p for p in changed if not owned(p) and p not in shared]
assert not outside, outside
assert {p for p in changed if p in shared} == shared
own_checks = []
for p in own_roots:
    frozen = {k: v for k, v in frozen_tree.items() if k.startswith(p + '/')}
    integrated = {k: v for k, v in candidate_tree.items() if k.startswith(p + '/')}
    assert frozen and frozen == integrated, p
    own_checks.append({'path': p, 'files': len(frozen), 'all_path_mode_type_blob_equal': True})

rows = {c: read(c, '_lab/catalog/projects.json') for c in [BASE, CANDIDATE]}
maps = {c: {r['path']: r for r in data} for c, data in rows.items()}
assert all(len(maps[c]) == len(rows[c]) for c in rows)
assert all(maps[CANDIDATE].get(p) == r for p, r in maps[BASE].items())
new_paths = sorted(set(maps[CANDIDATE]) - set(maps[BASE]))
assert new_paths == sorted(r['path'] for r in selected)
keyword_before = {p: r['keywords'] for p, r in maps[BASE].items() if 'keywords' in r}
assert all(maps[CANDIDATE][p].get('keywords') == k for p, k in keyword_before.items())

def batch_read(commit, paths):
    proc = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=ROOT,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    result = {}
    for p in paths:
        proc.stdin.write((commit + ':' + p + '\n').encode())
        proc.stdin.flush()
        header = proc.stdout.readline().decode().strip().split()
        assert len(header) == 3 and header[1] == 'blob', (p, header)
        data = proc.stdout.read(int(header[2]))
        assert proc.stdout.read(1) == b'\n'
        result[p] = data
    proc.stdin.close()
    assert proc.wait() == 0
    return result

def catalog_inputs(t):
    directories = {p.split('/')[0] for p in t if '/' in p}
    directories |= {str(Path(p).parent) for p in t if p.startswith('projects/') and len(Path(p).parts) == 3 and p.endswith('/project.json')}
    chosen = []
    for d in sorted(directories):
        if Path(d).name.startswith(('.', '_')):
            continue
        source = d + '/project.json'
        if source not in t:
            source = d + '/README.md'
        if source in t:
            chosen.append(source)
    return chosen

catalog_checks = {}
baseline_records = {}
for c in [BASE, CANDIDATE]:
    source_paths = catalog_inputs(trees[c])
    assert set(source_paths) == {r['source'] for r in rows[c]}
    paths = source_paths + ['_lab/catalog/build.py', '_lab/catalog/README.md', '_lab/catalog/projects.json']
    data = batch_read(c, paths)
    for r in rows[c]:
        assert sha(data[r['source']]) == r['source_sha256'], (c, r['path'])
    # Only small catalog inputs are materialized in the auditor-owned temporary
    # directory. No production implementation or reviewer checkout is copied.
    with tempfile.TemporaryDirectory(prefix='catalog-inputs-', dir=HERE) as temporary:
        temp = Path(temporary)
        for p, content in data.items():
            target = temp / p
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        run = subprocess.run([sys.executable, '-B', '_lab/catalog/build.py', '--check'],
                             cwd=temp, capture_output=True)
        assert run.returncode == 0, (c, run.stdout, run.stderr)
    catalog_checks[c] = {'original_builder_check_exit_code': run.returncode,
                        'stdout': run.stdout.decode(), 'stderr': run.stderr.decode(),
                        'input_files': len(source_paths), 'input_bytes': sum(len(data[p]) for p in source_paths),
                        'method': 'Original fixed Git builder executed against all fixed Git catalog source inputs in a temporary auditor-owned directory; temporary copy removed.',
                        'catalog_sha256': sha(data['_lab/catalog/projects.json']),
                        'catalog_readme_sha256': sha(data['_lab/catalog/README.md']),
                        'builder_sha256': sha(data['_lab/catalog/build.py'])}
    if c == BASE:
        for r in rows[c]:
            baseline_records[r['path']] = {'source': r['source'], 'source_sha256': r['source_sha256'],
                'row_sha256': sha(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()),
                'keywords': r.get('keywords')}

readme_before = blob(BASE, 'README.md')
readme_after = blob(CANDIDATE, 'README.md')
insertion = '[批次 d5305138：16 项作品、四项研究、实际运行与独立终审](_lab/batches/20261202-d5305138/gallery.md)\n\n'.encode()
assert readme_after.count(insertion) == 1
assert readme_after.replace(insertion, b'', 1) == readme_before
assert BATCH + '/gallery.md' in candidate_tree
assert blob(BASE, '_lab/catalog/build.py') == blob(OLDER_BASE, '_lab/catalog/build.py')
spec = 'Codex_自主研发实验室_项目说明书_v3.md'
assert blob(BASE, spec) == blob(OLDER_BASE, spec)
rule_paths = ['AGENTS.md', '_lab/AGENTS.md', '_lab/batches/AGENTS.md', '_lab/catalog/AGENTS.md', BATCH + '/AGENTS.md']
rule_inventory = {p: base_tree.get(p) for p in rule_paths}
assert all(v is None for v in rule_inventory.values())

own_rows = []
for r in selected:
    meta = read(CANDIDATE, r['path'] + '/project.json')
    row = maps[CANDIDATE][r['path']]
    assert row['project_id'] == meta['project_id'] and row['batch_id'] == meta['batch_id']
    assert row['status'] == meta['status'] == 'reviewed_pending_integration'
    assert meta['current_review']['status'] == 'pass' and meta['delivery']['delivered'] is False
    own_rows.append({'slot': r['slot'], 'path': r['path'], 'source_sha256': row['source_sha256'],
                    'status': row['status'], 'review_status': meta['current_review']['status'],
                    'delivered': meta['delivery']['delivered']})

result = {'auditor': '/root/release_audit', 'checked_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'base_commit': BASE, 'candidate_commit': CANDIDATE, 'frozen_batch_commit': FROZEN,
          'base_root_tree': git('rev-parse', BASE + '^{tree}').decode().strip(),
          'candidate_root_tree': git('rev-parse', CANDIDATE + '^{tree}').decode().strip(),
          'recursive_ls_tree_sha256': tree_digests,
          'base_tree_entries': len(base_tree), 'candidate_tree_entries': len(candidate_tree),
          'changed_files': len(changed), 'changed_scope_violations': outside,
          'unchanged_outside_owned_and_shared': True, 'own_subtrees': own_checks,
          'catalog_checks': catalog_checks,
          'base_catalog_records': baseline_records,
          'base_catalog_entries': len(rows[BASE]), 'candidate_catalog_entries': len(rows[CANDIDATE]),
          'base_metadata_entries': sum(r['source'].endswith('/project.json') for r in rows[BASE]),
          'base_legacy_entries': sum(r['source'].endswith('/README.md') for r in rows[BASE]),
          'base_keyword_entries': len(keyword_before), 'all_previous_rows_and_keywords_unchanged': True,
          'new_catalog_paths': new_paths, 'own_catalog_records': own_rows,
          'root_readme': {'base_sha256': sha(readme_before), 'candidate_sha256': sha(readme_after),
                          'base_bytes': len(readme_before), 'candidate_bytes': len(readme_after),
                          'exact_single_insertion': insertion.decode(), 'all_previous_bytes_preserved': True},
          'rules': {'spec_sha256': sha(blob(BASE, spec)), 'spec_matches_fully_read_version': True,
                    'ancestor_rule_paths': rule_inventory},
          'first_shared_worktree_check': {'result': 'Index needs rebuilding: README.md',
              'reason_observed': 'Root began materializing its candidate between initial clean HEAD observation and check. Subsequent worktree had 16 own project.json files and three modified shared files. This was not a fixed-baseline failure.',
              'resolution': 'Both base and candidate were independently regenerated using their exact immutable Git inputs; both exit 0.'},
          'verdict': 'preintegration_candidate_pass', 'remote_default_branch_delivery': 'pending'}
(OUT / 'audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
(OUT / 'root-readme.diff').write_bytes(git('diff', BASE, CANDIDATE, '--', 'README.md'))
print(json.dumps({k: result[k] for k in ['base_commit', 'candidate_commit', 'changed_files',
    'base_catalog_entries', 'candidate_catalog_entries', 'base_keyword_entries',
    'all_previous_rows_and_keywords_unchanged', 'verdict', 'remote_default_branch_delivery']}, ensure_ascii=False, indent=2))
