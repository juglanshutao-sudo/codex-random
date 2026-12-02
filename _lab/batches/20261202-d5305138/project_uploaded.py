"""Compute an exact partial Git tree including already verified immutable blobs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
BATCH = Path(__file__).resolve().parent


def main():
    path = Path(sys.argv[1])
    data = json.loads(path.read_text())
    known = set(json.loads((BATCH / 'transfers/blob-receipts.json').read_text())['objects'])
    attached = [row for row in data['pending_blobs'] if row['sha'] in known]
    with tempfile.TemporaryDirectory(prefix='d530-projection-') as temporary:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(temporary) / 'index'))
        subprocess.run(['git', 'read-tree', data['inline_tree']], cwd=ROOT, env=env, check=True)
        if attached:
            rows = '\0'.join(row['mode'] + ' ' + row['sha'] + '\t' + row['path'] for row in attached) + '\0'
            subprocess.run(['git', 'update-index', '-z', '--index-info'], cwd=ROOT, env=env, input=rows.encode(), check=True)
        data['uploaded_projection_tree'] = subprocess.check_output(['git', 'write-tree'], cwd=ROOT, env=env).decode().strip()
    data['attached_entries'] = [{key: row[key] for key in ('path', 'mode', 'type', 'sha')} for row in attached]
    data['target_commit'] = subprocess.check_output(['git', 'rev-parse', data['target_commit']], cwd=ROOT).decode().strip()
    output = json.dumps(data, ensure_ascii=False)
    path.write_text(output)
    print(json.dumps({'chars': len(output), 'inline': len(data['entries']), 'attached': len(attached),
                      'pending': len(data['pending_blobs']) - len(attached), 'target': data['target_commit'],
                      'tree': data['target_tree'], 'partial': data['uploaded_projection_tree']}))


if __name__ == '__main__':
    main()
