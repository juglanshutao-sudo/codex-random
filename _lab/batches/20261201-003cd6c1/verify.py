"""Verify batch membership, linked evidence and optionally the integrated catalog."""
import argparse
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
DEMAND_SLOTS = {5, 6, 7, 8, 11, 12}


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def verify(catalog, source):
    rows = []
    for path in sorted(ROOT.glob('*--003c--p*/project.json')):
        data = json.loads(path.read_text())
        rows.append(data)
        number = int(data['slot'][1:])
        check(data['batch_id'] == BATCH, path)
        check(data['project_path'].rstrip('/') == path.parent.name, path)
        check(data['project_id'] == BATCH + '-' + data['slot'], path)
        check(data['claim_sequence'] == 657 + number, path)
        check(data['owner'] == f'/root/p{number:02}', path)
        check(data['version'] == 'V3' and data['status'] == '已完成', path)
        check(data['exploratory'] == (number <= 4), path)
        check(data['demand_backed'] == (number in DEMAND_SLOTS), path)
        for entry in ['README.md', 'evidence/stages.md', data['demo'], *data['reviews']]:
            check((path.parent / entry).is_file(), f'{path}: missing {entry}')
        names = {Path(r).name for r in data['reviews']}
        kinds = ('method', 'reproduction', 'sources') if number <= 4 else (
            'practical' if number <= 8 else 'systems' if number in (12,13,16) else 'visual',)
        for kind in (*kinds, 'final'):
            check(f"{data['slot']}-{kind}.md" in names, (path, kind))
        if source:
            directory = path.parent.name
            subprocess.run(['git', 'diff', '--exit-code', '--quiet', data['source_version'], 'HEAD',
                            '--', directory, f':(exclude){directory}/project.json',
                            f':(exclude){directory}/README.md'], cwd=ROOT, check=True)
    check({r['slot'] for r in rows} == {f'P{i:02}' for i in range(1,17)} and len(rows) == 16,
          'Expected 16 distinct slots')
    check({r['category'] for r in rows} == set('ABCDEFG'), 'Category coverage mismatch')
    if catalog:
        full = json.loads((ROOT/'_lab/catalog/projects.json').read_text())
        found = [r for r in full if r.get('batch_id') == BATCH]
        check(len(found) == 16 and {r['project_id'] for r in found} ==
              {r['project_id'] for r in rows}, 'Integrated catalog mismatch')
        subprocess.run(['python3', ROOT/'_lab/catalog/build.py', '--check'], check=True)
    print('16 project IDs, 16 owner identities, 4 investigations, 6 documented needs, 7 categories')
    print('All relative demo, stage and independent review paths exist.')
    if source:
        print('All implementation and example trees match their independently reviewed source revisions.')
    if catalog:
        print(f'Current catalog reproduces exactly ({len(full)} entries; 16 in this batch).')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', action='store_true', help='compare reviewed revisions with committed HEAD')
    parser.add_argument('--catalog', action='store_true', help='verify the catalog on the integrated branch')
    args = parser.parse_args()
    verify(args.catalog, args.source)
