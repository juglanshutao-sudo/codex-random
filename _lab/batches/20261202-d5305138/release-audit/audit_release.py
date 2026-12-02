#!/usr/bin/env python3
"""Read-only fixed-tree release audit. Writes only its own audit directory."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import urllib.parse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EXCLUDED = {'project.json', 'docs/owner-report.md', 'docs/iterations.md'}

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('commit')
    parser.add_argument('--label', default='preflight')
    args = parser.parse_args()
    commit = git('rev-parse', args.commit).decode().strip()
    selected = json.loads(git('show', f'{commit}:_lab/batches/20261202-d5305138/selected.json'))
    projects = {x['path']: x for x in selected}
    listing = git('ls-tree', '-r', '-z', commit, '--', *projects)
    entries = []
    for line in listing.split(b'\0'):
        if not line:
            continue
        header, path = line.split(b'\t', 1)
        mode, kind, oid = header.decode().split()
        entries.append({'path': path.decode(), 'mode': mode, 'kind': kind, 'git_oid': oid})

    reader = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=ROOT,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    cache = {}
    text = {}
    for entry in entries:
        oid = entry['git_oid']
        if entry['kind'] != 'blob':
            continue
        if oid not in cache:
            reader.stdin.write((oid+'\n').encode()); reader.stdin.flush()
            actual_oid, actual_kind, raw_size = reader.stdout.readline().strip().split()
            size = int(raw_size)
            content = reader.stdout.read(size)
            assert len(content) == size and reader.stdout.read(1) == b'\n'
            assert actual_oid.decode() == oid and actual_kind == b'blob'
            digest = hashlib.sha256(content).hexdigest()
            small = None
            required_record = '/docs/reviews/' in entry['path'] and re.search(r'[^/]+-v3\.json$', entry['path'])
            if (size <= 256000 or required_record) and b'\0' not in content:
                try:
                    small = content.decode('utf-8')
                except UnicodeDecodeError:
                    pass
            cache[oid] = (digest, size, small)
        digest, size, small = cache[oid]
        entry.update(sha256=digest, bytes=size)
        if small is not None:
            text[entry['path']] = small
    reader.stdin.close(); reader.stdout.close()
    assert reader.wait() == 0
    paths = {e['path'] for e in entries}

    def exists(path):
        return path in paths or any(p.startswith(path.rstrip('/')+'/') for p in paths)

    issues = []
    report = {'audit_actor': '/root/release_audit', 'implementation_participation': False,
              'created_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'fixed_commit': commit, 'repository': 'juglanshutao-sudo/codex-random',
              'excluded_bookkeeping': sorted(EXCLUDED)+['docs/reviews/**'],
              'projects': [], 'manual_triage_candidates': issues}
    manifest = []
    markdown_missing = []
    runtime_references = []
    for project, chosen in projects.items():
        subset = [e for e in entries if e['path'].startswith(project+'/')]
        source = []
        for entry in subset:
            rel = entry['path'][len(project)+1:]
            if rel in EXCLUDED or rel.startswith('docs/reviews/'):
                continue
            if entry['kind'] != 'blob':
                issues.append({'kind': 'non_blob_production', **entry})
                continue
            source.append({'path': rel, 'mode': entry['mode'], 'sha256': entry['sha256'], 'bytes': entry['bytes']})
        source.sort(key=lambda x:x['path'])
        canonical = hashlib.sha256(json.dumps(source,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        manifest.append({'project':project,'source_sha256':canonical,'files':source})
        metadata = json.loads(text[f'{project}/project.json'])
        reviews = []
        for path, value in text.items():
            if path.startswith(project+'/docs/reviews/') and re.fullmatch(r'[^/]+-v3\.json', path.split('/docs/reviews/',1)[1]):
                record = json.loads(value)
                findings = record.get('findings',[])
                reviewer = record.get('reviewer')
                reviewer_identity = reviewer.get('identity') if isinstance(reviewer,dict) else reviewer
                reviews.append({'path':path, 'reviewer':reviewer_identity,
                                'verdict':record.get('verdict'),
                                'reviewed_commit':record.get('reviewed_commit'),
                                'reviewed_source_sha256':record.get('reviewed_source_sha256'),
                                'source_matches':record.get('reviewed_source_sha256') == canonical,
                                'is_independent_by_declared_role':reviewer_identity != metadata.get('owner') and (not isinstance(reviewer,dict) or reviewer.get('implementation_participation') is False),
                                'open_important': [f for f in findings if f.get('severity','').lower() in ('critical','important') and f.get('status') not in ('closed','resolved')],
                                'finding_statuses': [{k:f[k] for k in ('id','finding_id','severity','status') if k in f} for f in findings]})
        latest = [r for r in reviews if r['source_matches'] and r['verdict']=='pass' and r['is_independent_by_declared_role'] and not r['open_important']]
        n = 3 if chosen['research'] else 1
        missing_entry = []
        for key in ('demo','preview','review','owner_report','source_manifest','artifact_manifest','v3_reading_record','v3_frozen_protocol','v3_results'):
            value = metadata.get(key)
            if isinstance(value,str) and not value.startswith(('http:','https:')) and not exists(project+'/'+value):
                missing_entry.append({'key':key,'value':value})
        for key in ('project_id','slot','owner','path'):
            expected = chosen.get(key)
            if expected is not None and metadata.get(key) != expected:
                issues.append({'kind':'selected_metadata_mismatch','project':project,'key':key,'selected':expected,'metadata':metadata.get(key)})
        license_paths = [e['path'] for e in subset if re.search(r'(^|/)(LICENSE|COPYING|NOTICE)(\.|$)',e['path'],re.I) and '/docs/reviews/' not in e['path']]
        packages = [e['path'] for e in subset if e['path'].split('/')[-1] in ('pyproject.toml','requirements.txt','Makefile','CMakeLists.txt','package.json') and '/docs/reviews/' not in e['path']]
        row = {'slot':chosen['slot'],'project':project,'owner':metadata.get('owner'),'category':metadata.get('category'),
               'research':chosen['research'],'demand_selected':chosen['demand'],'version':metadata.get('version'),
               'metadata_status':metadata.get('status'),'source_sha256':canonical,'source_file_count':len(source),
               'source_bytes':sum(x['bytes'] for x in source),'review_count_required':n,
               'matching_pass_distinct_reviewers':len({r['reviewer'] for r in latest}),
               'fixed_review_gate_passes':len({r['reviewer'] for r in latest})>=n,
               'reviews':reviews,'missing_metadata_entry_paths':missing_entry,
               'license_paths':license_paths,'dependency_or_build_declarations':packages}
        report['projects'].append(row)

        for path,value in text.items():
            if not path.startswith(project+'/') or '/docs/reviews/' in path:
                continue
            relative = path[len(project)+1:]
            # Only runtime and reproducibility scripts; historic logs/docs are not executable dependencies.
            if Path(path).suffix in {'.py','.cpp','.cc','.c','.h','.hpp','.sh','.toml'}:
                for lineno,line in enumerate(value.splitlines(),1):
                    if re.search(r'/workspace/|/home/|/tmp/|\.\./[^\s\"\']*--d5305138|_lab/',line):
                        runtime_references.append({'path':path,'line':lineno,'text':line[:600]})
            if Path(path).suffix == '.md':
                unfenced = re.sub(r'```[\s\S]*?```','',value)
                for href in re.findall(r'!?\[[^\]\n]*\]\(([^)\n]+)\)',unfenced):
                    href = href.strip().split(' ',1)[0].strip('<>')
                    if not href or href.startswith(('#','http:','https:','mailto:','data:','sandbox:')):
                        continue
                    target = urllib.parse.unquote(href.split('#',1)[0].split('?',1)[0])
                    normalized=[]
                    for piece in (PurePosixPath(path).parent / target).parts:
                        if piece=='..':
                            if normalized: normalized.pop()
                        elif piece!='.': normalized.append(piece)
                    resolved='/'.join(normalized)
                    if not exists(resolved):
                        markdown_missing.append({'document':path,'href':href,'resolved':resolved})
    report['summary'] = {'projects':len(projects),'distinct_owners':len({x['owner'] for x in report['projects']}),
                         'research':sum(x['research'] for x in report['projects']),
                         'selected_demand':sum(x['demand_selected'] for x in report['projects']),
                         'source_files':sum(x['source_file_count'] for x in report['projects']),
                         'source_bytes':sum(x['source_bytes'] for x in report['projects']),
                         'fixed_review_gate_passes':sum(x['fixed_review_gate_passes'] for x in report['projects']),
                         'missing_metadata_entries':sum(len(x['missing_metadata_entry_paths']) for x in report['projects']),
                         'markdown_missing_candidates':len(markdown_missing),'runtime_reference_candidates':len(runtime_references)}
    out = HERE / args.label
    out.mkdir(exist_ok=True)
    for name,data in [('audit.json',report),('source-manifests.json',manifest),('markdown-link-triage.json',markdown_missing),('runtime-reference-triage.json',runtime_references)]:
        (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report['summary'],ensure_ascii=False,indent=2))
    for row in report['projects']:
        print(row['slot'],row['source_file_count'],row['source_sha256'],f"reviews {row['matching_pass_distinct_reviewers']}/{row['review_count_required']}",row['missing_metadata_entry_paths'])
    print('Output:',out)

if __name__ == '__main__':
    main()
