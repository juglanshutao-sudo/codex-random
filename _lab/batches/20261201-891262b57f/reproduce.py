"""Run the projects' public test entry points and save one log per project."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
PY = sys.executable
BROWSER = {
    8: ['browser_check.py', 'evidence/v3/proof.html'],
    9: ['tests/browser.py', '--evidence'],
    10: ['tests/browser.py', '--output'],
    11: ['browser_check.py', '--out'],
    12: ['tests/browser.py', '--evidence'],
}
CORE = {
    9: [['node', 'tests/audio.js'], ['node','tests/relay.js']],
    10: [['node', 'tests/core.cjs']],
    11: [['node', 'test-optics.js'], ['node', 'test-print.js'], ['node','test-view.js']],
    12: [[PY, '-B', 'experiment.py', '--check'], ['node', 'tests/logic.js'], ['node','tests/strategy.js']],
}


def run(project, out, temp, browser):
    slot = f'P{project:02d}'
    directory, = ROOT.glob(f'*--891262b57f--{slot.lower()}')
    commands = list(CORE.get(project, [[PY, '-B', '-m', 'unittest', '-v']]))
    if browser and project in BROWSER:
        commands.append([PY, '-B', *BROWSER[project], str(temp / slot)])
    additional_browser = {
        9: ['tests/layout.py', '--evidence'],
        11: ['check_release.py', '--out'],
        12: ['tests/mobile_station.py', '--evidence'],
    }
    if browser and project in additional_browser:
        commands.append([PY, '-B', *additional_browser[project], str(temp / (slot+'-recheck'))])
    environment = dict(os.environ, OPENBLAS_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    environment.setdefault('XDG_CONFIG_HOME', str(temp/'config'))
    environment.setdefault('XDG_CACHE_HOME', str(temp/'cache'))
    records = []
    with (out/f'{slot}.log').open('w', encoding='utf-8') as log:
        for command in commands:
            print('$', shlex.join(command), file=log, flush=True)
            try:
                done = subprocess.run(command, cwd=directory, env=environment,
                                      stdout=log, stderr=subprocess.STDOUT, check=False)
                code = done.returncode
            except OSError as error:
                print(error, file=log)
                code = 127
            records.append({'argv': [Path(command[0]).name,*command[1:]], 'returncode': code})
    print(slot, 'pass' if all(row['returncode']==0 for row in records) else 'failed', flush=True)
    return records


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True,help='new directory for logs and summary')
    parser.add_argument('--browser',action='store_true',help='also run the operated browser regressions; requires Chromium, Playwright and a loopback socket')
    parser.add_argument('projects',type=int,nargs='*',help='project numbers 1 to 16; default all')
    args=parser.parse_args()
    projects=args.projects or list(range(1,17))
    if any(i not in range(1,17) for i in projects):
        parser.error('project numbers must be between 1 and 16')
    args.out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(prefix='lab-verify-') as path:
        temp=Path(path)
        results={f'P{i:02d}':run(i,args.out,temp,args.browser) for i in projects}
    (args.out/'summary.json').write_text(json.dumps(results,indent=2)+'\n')
    return int(any(row['returncode'] for rows in results.values() for row in rows))


if __name__=='__main__':
    raise SystemExit(main())
