"""Prepare a scoped immutable Git delta; large/binary files are listed without loading them."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BATCH = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def prepare(base, target, inline_limit=200000, shared=False):
    selected = json.loads((BATCH / 'selected.json').read_text())
    paths = [r['path'] for r in selected] + ['_lab/batches/20261202-d5305138']
    if shared:
        paths += ['README.md', '_lab/catalog/README.md', '_lab/catalog/projects.json']
    changed = git('diff', '--no-renames', '--name-only', '-z', base, target, '--', *paths)
    # A new path may reuse an immutable blob already present in the verified
    # remote base. Refer to that object directly instead of uploading it again.
    base_blobs = set()
    base_entries = {}
    for record in git('ls-tree', '-r', '-z', base).split(b'\0'):
        if record:
            metadata_raw, name = record.split(b'\t', 1)
            metadata = metadata_raw.decode().split()
            base_entries[name.decode()] = metadata
            if metadata[1] == 'blob':
                base_blobs.add(metadata[2])
    entries, pending, index_rows = [], [], []
    for path in changed.decode().split('\0'):
        if not path:
            continue
        line = git('ls-tree', '-z', target, '--', path)
        if not line:
            # GitHub requires mode/type even when sha=null deletes an entry.
            prior_mode, prior_kind, _ = base_entries[path]
            entries.append({'path': path, 'mode': prior_mode, 'type': prior_kind, 'sha': None})
            index_rows.append('0 ' + '0' * 40 + '\t' + path)
            continue
        metadata, _ = line.rstrip(b'\0').split(b'\t', 1)
        mode, kind, sha = metadata.decode().split()
        # Preserve negative-test symlink fixtures as Git link blobs. Read their
        # target text from the immutable object, never dereference the link.
        # Production symlinks still require separate review and are not accepted.
        review_link = mode == '120000' and '/docs/reviews/' in path
        if kind != 'blob' or (mode not in ('100644', '100755') and not review_link):
            raise ValueError(f'Unsupported tree entry: {path}')
        if any(p in ('__pycache__', '.venv', 'node_modules', '.git') for p in Path(path).parts):
            raise ValueError(f'Cache or dependency leaked into snapshot: {path}')
        row = {'path': path, 'mode': mode, 'type': 'blob'}
        if sha in base_blobs:
            entries.append({**row, 'sha': sha})
            index_rows.append(f'{mode} {sha}\t{path}')
            continue
        raw = git('cat-file', 'blob', sha)
        try:
            if len(raw) > inline_limit or b'\0' in raw:
                raise UnicodeError('large or binary')
            text = raw.decode('utf-8')
        except UnicodeError:
            pending.append({**row, 'sha': sha, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
        else:
            entries.append({**row, 'content': text})
            index_rows.append(f'{mode} {sha}\t{path}')
    with tempfile.TemporaryDirectory(prefix='d530-transfer-') as temporary:
        environment = dict(os.environ, GIT_INDEX_FILE=str(Path(temporary) / 'index'))
        subprocess.run(['git', 'read-tree', base], cwd=ROOT, env=environment, check=True)
        if index_rows:
            subprocess.run(['git', 'update-index', '-z', '--index-info'], cwd=ROOT, env=environment,
                           input=('\0'.join(index_rows) + '\0').encode(), check=True)
        inline_tree = subprocess.check_output(['git', 'write-tree'], cwd=ROOT, env=environment).decode().strip()
    return {'base_commit': base, 'base_tree': git('rev-parse', base + '^{tree}').decode().strip(),
            'target_commit': target, 'target_tree': git('rev-parse', target + '^{tree}').decode().strip(),
            'inline_tree': inline_tree, 'entries': entries, 'pending_blobs': pending}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base')
    parser.add_argument('target')
    parser.add_argument('--out', required=True)
    parser.add_argument('--inline-limit', type=int, default=200000)
    parser.add_argument('--shared', action='store_true')
    args = parser.parse_args()
    result = prepare(args.base, args.target, args.inline_limit, args.shared)
    output = json.dumps(result, ensure_ascii=False)
    Path(args.out).write_text(output)
    print(json.dumps({'chars': len(output), 'inline': len(result['entries']), 'pending': len(result['pending_blobs']),
                      'target': args.target, 'tree': result['target_tree']}))


if __name__ == '__main__':
    main()
