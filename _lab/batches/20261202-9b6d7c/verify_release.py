"""Verify this batch's Git-backed manifest and its final review evidence."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args]).decode().strip()


def validate_item(record, spec):
    path = ROOT / spec['project_path']
    item = json.loads((path / 'project.json').read_text())
    assert item['batch_id'] == BATCH and item['project_id'] == spec['project_id']
    for name in ('README.md', item['demo']):
        assert (path / name).is_file(), (path.name, name)
    assert item['run'].strip()
    roles = set()
    for review in record['final_reviews']:
        assert review['agent'] != spec['owner'] and review['agent'] not in roles
        roles.add(review['agent'])
        report = path / review['path']
        assert report.is_file()
        assert hashlib.sha256(report.read_bytes()).hexdigest() == review['sha256'], report
        assert git('merge-base', '--is-ancestor', review['code_commit'], 'HEAD') == ''
    assert len(roles) >= (3 if record['research'] else 1)
    return item


def main():
    if not __debug__:
        raise SystemExit("This verifier requires Python without -O or PYTHONOPTIMIZE.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=HERE / 'release.json')
    records = json.loads(parser.parse_args().manifest.read_text())
    assert len(records) == 16
    for index, record in enumerate(records, 1):
        slot = f'P{index:02}'
        assert record['slot'] == slot
        spec = json.loads((HERE / 'briefs' / f'{slot}.json').read_text())
        item = validate_item(record, spec)
        print(slot, item['title'], len(record['final_reviews']), item['demo'])
    assert sum(row['research'] for row in records) >= 4
    assert sum(row['demand'] for row in records) >= 4


if __name__ == '__main__':
    main()
