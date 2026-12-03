"""Test each project's Git tree in a clean temporary directory."""
import argparse
import concurrent.futures
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT = [['python', '-B', '-m', 'unittest', 'discover', '-v']]
TESTS = {
    'P06': [['python', '-B', 'verify.py']],
    'P07': [['python', '-B', 'tests/test_cli.py']],
    'P09': [['node', 'tests/geometry.js']],
    'P10': [['python', '-B', 'test_demand.py']],
    'P11': [['python', '-B', 'verify.py', '--replay']],
    'P12': [['python', '-B', name] for name in ('verify.py', 'verify_publish.py', 'verify_seams.py')],
    'P14': [['python', '-B', name] for name in ('verify.py', 'verify_puzzle.py')],
}

def check(project, revision, browser):
    slot, folder = project['slot'], project['project_path']
    archive = subprocess.check_output(['git', '-C', str(ROOT), 'archive', revision + ':' + folder])
    results = []
    with tempfile.TemporaryDirectory(prefix=slot+'-') as temp:
        with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
            stream.extractall(temp, filter='data')
        commands = list(TESTS.get(slot, DEFAULT))
        if browser and slot == 'P09':
            commands.extend([['python', '-B', 'tests/mixed_proofs.py'],
                             ['python', '-B', 'tests/browser.py', '--output', 'runner-output']])
        for command in commands:
            process = subprocess.run(command, cwd=temp, text=True, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, timeout=360)
            results.append({'command': command, 'exit': process.returncode,
                            'output': process.stdout.strip()})
    return {'slot': slot, 'checks': results}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision', help='Git revision holding all project files')
    parser.add_argument('--browser', action='store_true', help='Include Chromium interaction and PDF export')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    rev = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', '--verify',
                                   args.revision+'^{commit}'], text=True).strip()
    candidates = json.loads((HERE/'candidates.json').read_text())['selected']
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(check, p, rev, args.browser) for p in candidates]
        results = [j.result() for j in jobs]
    args.out.write_text(json.dumps({'revision': rev, 'projects': results}, ensure_ascii=False, indent=2)+'\n')
    for result in results:
        print(result['slot'], ', '.join(str(c['exit']) for c in result['checks']))
    return int(any(c['exit'] != 0 for r in results for c in r['checks']))

if __name__ == '__main__':
    raise SystemExit(main())
