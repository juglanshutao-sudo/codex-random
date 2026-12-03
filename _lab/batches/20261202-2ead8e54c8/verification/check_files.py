"""Verify the published files and follow the batch's canonical project entry points."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCH = HERE.parent
ROOT = BATCH.parents[2]

def main():
    seen = set()
    errors = []
    for row in (HERE/'files.sha256').read_text().splitlines():
        expected, name = row.split('  ', 1)
        path = (ROOT/name).resolve()
        if name in seen or not path.is_relative_to(ROOT) or not path.is_file():
            errors.append(name)
        elif sha256(path.read_bytes()).hexdigest() != expected:
            errors.append(name)
        seen.add(name)
    briefs = sorted((BATCH/'briefs').glob('P??.json'))
    assert len(briefs) == 16
    for brief in briefs:
        data = json.loads(brief.read_text())
        folder = ROOT/data['directory']
        meta = json.loads((folder/'project.json').read_text())
        assert meta['project_id'] == BATCH.name+'-'+brief.stem
        for name in ['README.md', meta['demo'], meta['review']]:
            assert (folder/name).is_file() and (folder/name).relative_to(ROOT).as_posix() in seen
    if errors:
        raise SystemExit('Missing or changed files:\n'+'\n'.join(errors))
    print(f'{len(seen)} published files matched SHA-256. 16 project directories, demos and review entry points verified.')

if __name__ == '__main__':
    main()
