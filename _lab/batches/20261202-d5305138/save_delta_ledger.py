"""Persist staged blob identities before upload; does not claim remote existence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
BATCH = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base_commit')
    args = parser.parse_args()
    base = git('rev-parse', args.base_commit).decode().strip()
    stage = {}
    for entry in git('ls-files', '-s', '-z').split(b'\0'):
        if entry:
            fields, path = entry.split(b'\t', 1)
            mode, oid, number = fields.decode().split()
            if number != '0':
                raise ValueError('Resolve index conflicts before preparing a checkpoint')
            stage[path.decode()] = (mode, oid)
    rows = []
    for path in git('diff', '--cached', '--name-only', '-z', base).decode().split('\0'):
        if not path:
            continue
        if path not in stage:
            rows.append({'path': path, 'sha': None})
            continue
        mode, oid = stage[path]
        data = git('cat-file', 'blob', oid)
        rows.append({'path': path, 'mode': mode, 'sha': oid, 'bytes': len(data),
                     'sha256': hashlib.sha256(data).hexdigest()})
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = BATCH / 'transfers' / f'staged-{stamp}.json'
    document = {'kind': 'staged delta inventory; not an upload receipt', 'base_commit': base,
                'payload_tree_before_this_ledger': git('write-tree').decode().strip(),
                'created_utc': stamp, 'files': rows}
    out.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n')
    git('add', str(out.relative_to(ROOT)))
    print(json.dumps({'ledger': str(out.relative_to(ROOT)), 'files': len(rows)}))


if __name__ == '__main__':
    main()
