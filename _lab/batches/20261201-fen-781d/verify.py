#!/usr/bin/env python3
"""Check the published Fen cohort and optionally run each project's verification commands."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def validate(slot, directory, data, run):
    if data.get('batch_id') != BATCH.name or data.get('project_id') != f'{BATCH.name}-{slot}':
        raise ValueError('project identity mismatch')
    if data.get('directory') != directory.name:
        raise ValueError('directory mismatch')
    for key in ('demo', 'review'):
        target = (directory / data[key]).resolve()
        if not target.is_relative_to(ROOT) or not target.is_file():
            raise ValueError(f'missing {key}: {target}')
    evidence = data['verification']
    reviewers = evidence['independent_reviewers']
    if data['owner'] in reviewers or len(set(reviewers)) < (3 if data['exploratory'] else 1):
        raise ValueError('independent reviewer coverage')
    for filename, digest in evidence['sha256'].items():
        file = (directory / filename).resolve()
        if not file.is_relative_to(directory) or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f'verified content changed: {filename}')
    if run:
        for command in evidence['commands']:
            subprocess.run(command, cwd=directory, check=True,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='also execute recorded project tests')
    parser.add_argument('--slot', choices=[f'P{i:02}' for i in range(1, 17)])
    args = parser.parse_args()
    slots = [args.slot] if args.slot else [f'P{i:02}' for i in range(1, 17)]
    errors = []
    for slot in slots:
        try:
            directories = [p for p in ROOT.glob(f'*--fen--{slot.lower()}') if (p/'project.json').is_file()]
            if len(directories) != 1:
                raise ValueError(f'expected one published project, found {len(directories)}')
            directory = directories[0]
            data = json.loads((directory / 'project.json').read_text())
            validate(slot, directory, data, args.run)
            print(f'{slot} {data["title"]}: verified', flush=True)
        except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
            errors.append(f'{slot}: {exc}')
    if errors:
        sys.exit('\n'.join(errors))


if __name__ == '__main__':
    main()
