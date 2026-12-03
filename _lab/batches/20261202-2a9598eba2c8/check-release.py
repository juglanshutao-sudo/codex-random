"""Run the recorded checks on isolated copies of the selected release projects."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check_project(row, destination):
    project = ROOT / row['directory']
    metadata = json.loads((project / 'project.json').read_text())
    assert metadata['project_id'] == row['project_id']
    assert metadata['batch_id'] == '20261202-2a9598eba2c8'
    required = ['README.md', 'project.json', row['demo'], *row['independent_reports']]
    for item in required:
        if not (project / item).is_file():
            raise FileNotFoundError(project / item)
    trial = destination / row['slot']
    shutil.copytree(project, trial, ignore=shutil.ignore_patterns('__pycache__', 'node_modules', '.venv', '.pytest_cache'))
    executed = []
    for command in row['commands']:
        tokens = [sys.executable if token == '{python}' else token for token in command]
        started = time.monotonic()
        completed = subprocess.run(tokens, cwd=trial, env={**os.environ, 'PYTHONDONTWRITEBYTECODE':'1',
                                                   'OMP_NUM_THREADS':'1', 'OPENBLAS_NUM_THREADS':'1'},
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = completed.stdout
        sys.stdout.buffer.write(output[-2400:] if completed.returncode else b'')
        executed.append({'command': command, 'exit': completed.returncode,
                         'log_sha256': hashlib.sha256(output).hexdigest(), 'seconds': round(time.monotonic()-started, 3),
                         'tail':output.decode('utf-8', errors='replace').splitlines()[-5:]})
        if completed.returncode:
            break
    return {'slot': row['slot'], 'title': metadata['title'], 'commands': executed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slots', nargs='*', help='例如 P01 P08。省略时运行全部。')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    manifest = json.loads((HERE / 'release.json').read_text())
    rows = manifest['projects']
    assert len(rows) == len({r['directory'] for r in rows}) == 16
    wanted = set(args.slots) if args.slots else {r['slot'] for r in rows}
    if wanted - {r['slot'] for r in rows}:
        parser.error('未知的项目槽位')
    results = []
    with tempfile.TemporaryDirectory(prefix='lab-release-') as tmp:
        for row in rows:
            if row['slot'] in wanted:
                result = check_project(row, Path(tmp))
                results.append(result)
                print(row['slot'], ' '.join(str(c['exit']) for c in result['commands']), flush=True)
    if args.output:
        args.output.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return int(any(c['exit'] for row in results for c in row['commands']))


if __name__ == '__main__':
    raise SystemExit(main())
