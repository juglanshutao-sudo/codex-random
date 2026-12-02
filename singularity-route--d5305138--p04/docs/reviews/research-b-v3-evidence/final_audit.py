"""Final B-only source-scope and evidence audit; no production mutation."""
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import time

started = datetime.datetime.now(datetime.timezone.utc).isoformat()
clock = time.perf_counter()
root = Path(__file__).resolve().parents[4]
here = Path(__file__).resolve().parent
commit = 'eb665a5eafc64770f460865916af62aa43357839'
projects = {
    'bridge-ratio--d5305138--p01': ('d4a56cabbd0a7844cb208276f6e54ecff9eb995b0eee5cdce219b1d3fcbd9b1c', 57),
    'sqrt-observer--d5305138--p02': ('2b623e5872147170b6adf0e21e979bf9737cc77c311172504f67811f41ec0556', 32),
    'constraint-rig--d5305138--p03': ('a696207fdb06d56eb1e59d6ea351022b0bb755c42cd7a8cc1beba3d87faac189', 65),
    'singularity-route--d5305138--p04': ('17168cc1437a213cfd7376a6577e4b180c84d92329bf0f5a89abcec750c48112', 85),
}
spec = importlib.util.spec_from_file_location('source_manifest', root / '_lab/batches/20261202-d5305138/source_manifest.py')
manifest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manifest)
results = []
for name, (digest, count) in projects.items():
    project = root / name
    expected = manifest.manifest(commit, name)
    assert expected['source_sha256'] == digest and len(expected['files']) == count
    rows = []
    for row in expected['files']:
        path = project / row['path']
        assert path.is_file(), str(path)
        actual = dict(path=row['path'], mode='100755' if path.stat().st_mode & 0o111 else '100644',
                      sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size)
        assert actual == row, (name, row, actual)
        rows.append(actual)
    canonical = hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    assert canonical == digest
    scope = {r['path'] for r in rows}
    extras = []
    for path in project.rglob('*'):
        if not path.is_file():
            continue
        rel = path.relative_to(project)
        text = str(rel)
        if text in scope or text in manifest.BOOKKEEPING or text.startswith('docs/reviews/'):
            continue
        if any(x in rel.parts for x in ('__pycache__', '.pytest_cache')) or text.endswith('.pyc'):
            continue
        extras.append(text)
    assert not extras, (name, extras)
    review_dir = project / 'docs/reviews'
    report = json.loads((review_dir / 'research-b-v3.json').read_text())
    assert report['reviewer'] == '/root/research_b' and report['role'] == 'B'
    assert report['implementation_participation'] is False and report['verdict'] == 'pass'
    assert report['reviewed_commit'] == report['remote_commit'] == commit
    assert report['reviewed_tree'] == expected['project_tree']
    assert report['reviewed_source_sha256'] == digest
    assert report['findings'] == []
    checked_links = []
    for version in ('v1', 'v3'):
        md = review_dir / ('research-b-' + version + '.md')
        for match in re.finditer(r'!?\[[^\]]*\]\(([^)]+)\)', md.read_text()):
            target = match.group(1)
            if target.startswith(('http://', 'https://', '#', 'mailto:')):
                continue
            target = target.split('#', 1)[0]
            path = Path(target.removeprefix('sandbox:')) if target.startswith('sandbox:') else md.parent / target
            assert path.exists(), (name, str(md), target)
            checked_links.append(str(path.relative_to(project)) if path.is_relative_to(project) else str(path))
    paths = report['reproduction_paths'] + report['evidence_paths'] + [report['report'], report['prior_review']]
    for observation in report.get('observations', []):
        paths.extend(observation['evidence'])
    for target in paths:
        assert (project / target).exists(), (name, target)
    commands = json.loads((review_dir / 'research-b-v3-evidence/commands.json').read_text())
    for command in commands:
        for field in ('stdout', 'stderr'):
            assert (project / command[field]).is_file(), (name, command['label'], field)
    results.append(dict(project=name, commit=commit, project_tree=expected['project_tree'],
                        source_sha256=digest, workspace_canonical_sha256=canonical, file_count=count,
                        mismatches=[], untracked_production_files=[], markdown_links_checked=len(checked_links),
                        json_evidence_paths_checked=len(paths), command_log_pairs_checked=len(commands),
                        report_identity_and_binding_match=True, all_links_exist=True))

restoration = json.loads((here / 'v1-image-restoration.json').read_text())
for item in restoration['records']:
    assert hashlib.sha256(Path(item['destination']).read_bytes()).hexdigest() == item['sha256']

result = dict(reviewer='/root/research_b', checked_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
              commit=commit, all_passed=True, total_production_files=sum(x['file_count'] for x in results),
              restored_v1_image_hashes_checked=len(restoration['records']), projects=results)
body = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
(here / 'final-four-source-audit.json').write_text(body)
(here / 'report-integrity.json').write_text(body)
(here / 'final-four-source-and-evidence.stdout.txt').write_text(body)
(here / 'final-four-source-and-evidence.stderr.txt').write_text('')
commands = json.loads((here / 'commands.json').read_text())
commands.append(dict(label='final-four-source-and-evidence', cwd=str(root / 'singularity-route--d5305138--p04'),
                     command=['env', 'PYTHONDONTWRITEBYTECODE=1', 'python', 'docs/reviews/research-b-v3-evidence/final_audit.py'],
                     started_at_utc=started, returncode=0, elapsed_seconds=time.perf_counter()-clock,
                     stdout='docs/reviews/research-b-v3-evidence/final-four-source-and-evidence.stdout.txt',
                     stderr='docs/reviews/research-b-v3-evidence/final-four-source-and-evidence.stderr.txt'))
(here / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
report_path = here.parent / 'research-b-v3.json'
report = json.loads(report_path.read_text())
report['commands'] = commands
report['final_scope_and_evidence_audit'] = 'docs/reviews/research-b-v3-evidence/final-four-source-audit.json'
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(body, end='')
