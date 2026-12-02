"""Validate this batch's public release records and run their documented smoke suites."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import os

BATCH = '20261201-423832b170'
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check(run_tests):
    errors = []
    projects = []
    for n in range(1, 17):
        slot = f'P{n:02}'
        matches = list(ROOT.glob(f'*--423832--{slot.lower()}/project.json'))
        if len(matches) != 1:
            errors.append(f'{slot}: expected one metadata file, found {len(matches)}')
            continue
        path = matches[0].parent
        data = json.loads(matches[0].read_text())
        projects.append(data)
        if (data['batch_id'], data['project_id'], data['owner']) != (
                BATCH, BATCH + '-' + slot, '/root/' + slot.lower()):
            errors.append(f'{slot}: inconsistent identity')
        for key in ['demo','review']:
            if not (path/data[key]).is_file():
                errors.append(f'{slot}: missing {key} file')
        for filename, digest in data['verified_files'].items():
            file = path/filename
            if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                errors.append(f'{slot}: checked version differs for {filename}')
        roles = data['independent_reviews']
        if len({r['reviewer'] for r in roles if r['reviewer'] != data['owner']}) < (3 if n <= 4 else 1):
            errors.append(f'{slot}: missing independent reviewers')
        for review in roles:
            if not (ROOT/review['path']).is_file():
                errors.append(f'{slot}: missing review {review["path"]}')
        if run_tests:
            argv = data['test_command']
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            print(slot, path.name, argv, flush=True)
            if subprocess.run(argv, cwd=path, env=env).returncode:
                errors.append(f'{slot}: verification command failed')
    if sum(bool(p.get('demand_evidence')) for p in projects) < 4:
        errors.append('Fewer than four records link demand evidence')
    for error in errors:
        print(error, file=sys.stderr)
    print(f'{len(projects)}/16 project records, {len(errors)} errors')
    return bool(errors)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='also run each project test command')
    sys.exit(check(parser.parse_args().run))
