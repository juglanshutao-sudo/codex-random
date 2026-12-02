"""Export an exact owned Git snapshot for the authenticated GitHub connector.

This does not perform network writes. JSON is emitted in bounded batches; binary
entries are uploaded as blobs before their hashes are put in a tree transaction.
"""
import argparse
import base64
import json
import subprocess
from pathlib import Path


def git(*args):
    return subprocess.check_output(['git', *args])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('commit')
    parser.add_argument('--start', type=int, default=0)
    parser.add_argument('--limit', type=int, default=30)
    parser.add_argument('--paths', nargs='*')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    selected = json.loads((root / 'selected.json').read_text())
    allowed = [p['path'] for p in selected] + ['_lab/batches/20261202-d5305138']
    paths = args.paths or allowed
    if any(p not in allowed for p in paths):
        raise SystemExit('Only this batch\'s owned paths may be exported')
    records = []
    for raw in git('ls-tree', '-r', '-z', args.commit, '--', *paths).split(b'\0'):
        if not raw:
            continue
        meta, path = raw.split(b'\t', 1)
        mode, kind, sha = meta.decode().split()
        path = path.decode('utf-8')
        if kind != 'blob' or mode not in ('100644', '100755'):
            raise SystemExit(f'Unsupported entry: {mode} {kind} {path}')
        if any(part in ('__pycache__', '.venv', 'node_modules', '.git') for part in Path(path).parts):
            raise SystemExit(f'Cache/dependency leaked into commit: {path}')
        records.append((mode, sha, path))
    result = []
    for mode, sha, path in records[args.start:args.start + args.limit]:
        content = git('cat-file', 'blob', sha)
        row = dict(path=path, mode=mode, type='blob', local_blob_sha=sha, size=len(content))
        try:
            row['content'] = content.decode('utf-8')
        except UnicodeDecodeError:
            row['base64'] = base64.b64encode(content).decode('ascii')
        result.append(row)
    print(json.dumps(dict(commit=args.commit, total=len(records), start=args.start,
                          next=args.start + len(result), entries=result), ensure_ascii=False))


if __name__ == '__main__':
    main()
