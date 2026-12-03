"""Run the batch's release checks from disposable copies of the selected projects."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]

def run(project, slot, commands, timeout):
    with tempfile.TemporaryDirectory(prefix=slot.lower()+'-replay-') as temp:
        work = Path(temp) / project.name
        shutil.copytree(project, work)
        for arguments in commands:
            args = [sys.executable if word == '{python}' else word for word in arguments]
            print(f'[{slot}] {subprocess.list2cmdline(args)}', flush=True)
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', MPLCONFIGDIR=str(Path(temp)/'mpl'))
            subprocess.run(args, check=True, cwd=work, env=env, timeout=timeout)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slots', nargs='*', help='P01 … P16, default all')
    parser.add_argument('--timeout', type=int, default=300, help='seconds per command')
    args = parser.parse_args()
    projects = json.loads((BATCH/'registration.json').read_text())['slots']
    checks = json.loads((BATCH/'checks.json').read_text())
    targets = args.slots or list(projects)
    for slot in targets:
        if slot not in projects or slot not in checks:
            parser.error(f'Unknown or unconfigured slot {slot}')
        run(ROOT/projects[slot], slot, checks[slot], args.timeout)
    print(f'Passed {len(targets)} project replay(s).')

if __name__ == '__main__':
    main()
