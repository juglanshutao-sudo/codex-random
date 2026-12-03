"""Check saved files, then optionally replay each project's published checks in isolation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def verify_slot(slot, run):
    folder = ROOT / slot['path']
    for rel, expected in slot['sha256'].items():
        if hashlib.sha256((folder / rel).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{folder.name}/{rel} differs from the release")
    for review in slot['reviews']:
        if not (HERE / review).is_file():
            raise ValueError('Missing independent review ' + review)
    if not run:
        return
    with tempfile.TemporaryDirectory(prefix='cc15-replay-') as temp:
        work = Path(temp) / folder.name
        shutil.copytree(folder, work)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', MPLCONFIGDIR=temp,
                   XDG_CACHE_HOME=temp)
        for args in slot['checks']:
            command = [sys.executable if word == '@python' else word for word in args]
            print(' +', ' '.join(command), flush=True)
            subprocess.run(command, cwd=work, env=env, check=True, timeout=600)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slots', nargs='*', help='e.g. P02 P07; default is all')
    parser.add_argument('--run', action='store_true', help='also execute saved tests in temporary copies')
    args = parser.parse_args()
    manifest = json.loads((HERE / 'release.json').read_text())
    index = {s['slot']: s for s in manifest['slots']}
    if len(index) != 16 or set(index) != {f'P{i:02d}' for i in range(1,17)}:
        parser.error('Release must enumerate every registered slot')
    missing = set(args.slots) - set(index)
    if missing:
        parser.error('Unknown slot(s): '+', '.join(sorted(missing)))
    checks = args.slots or sorted(index)
    for key in checks:
        verify_slot(index[key], args.run)
        print(f'{key} {index[key]["path"]} checked', flush=True)
    print(f'{len(checks)} project(s) checked.')


if __name__ == '__main__':
    main()
