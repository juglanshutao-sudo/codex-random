"""Bind committed production bytes to reviews, excluding self-referential bookkeeping."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BOOKKEEPING = {'project.json', 'docs/owner-report.md', 'docs/iterations.md'}


def manifest(commit, project):
    selected = json.loads((Path(__file__).parent / 'selected.json').read_text())
    if project not in {row['path'] for row in selected}:
        raise ValueError('Expected a registered directory from this batch')
    tree = subprocess.check_output(['git', 'rev-parse', f'{commit}:{project}'], cwd=ROOT, text=True).strip()
    listing = subprocess.check_output(['git', 'ls-tree', '-r', '-z', commit, '--', project], cwd=ROOT)
    rows = []
    for item in listing.split(b'\0'):
        if not item:
            continue
        fields, name = item.split(b'\t', 1)
        mode, kind, oid = fields.decode().split()
        name = name.decode()
        relative = name[len(project) + 1:]
        if relative in BOOKKEEPING or relative.startswith('docs/reviews/'):
            continue
        if kind != 'blob':
            raise ValueError(f'Unsupported non-file entry: {name}')
        data = subprocess.check_output(['git', 'cat-file', 'blob', oid], cwd=ROOT)
        rows.append({'path': relative, 'mode': mode, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
    if not rows:
        raise ValueError('No project source files found')
    rows.sort(key=lambda row: row['path'])
    canonical = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
    return {'commit': commit, 'project': project, 'project_tree': tree,
            'source_sha256': hashlib.sha256(canonical).hexdigest(), 'files': rows,
            'excluded_bookkeeping': sorted(BOOKKEEPING) + ['docs/reviews/**']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('commit')
    parser.add_argument('project')
    parser.add_argument('--summary', action='store_true')
    args = parser.parse_args()
    result = manifest(args.commit, args.project)
    if args.summary:
        result['file_count'] = len(result.pop('files'))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
