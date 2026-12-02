#!/usr/bin/env python3
"""Run per-project delivery acceptance from independent Git archives (Python 3.12+).

From the repository root:
    python path/to/acceptance.py --rev <commit> --out acceptance P01 P09
The output directory is relative to the caller. Without slots all 16 run.
Requirements are the projects' documented Python, Node and system dependencies.
P11 also exercises PNG and score downloads using Chromium and loopback HTTP.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path


def compare(directory, names):
    return 'for f in ' + names + '; do cmp "' + directory + '/$f" "replay/$f" || exit 1; done'


UNIT = 'python -m unittest -v'
SUBDIR_UNIT = 'python -m unittest discover -s tests -v'
RECIPES = {
    'P01': [UNIT, 'python damage.py examples/four-pixels.json --penalty 24 --frontier > replay/example.json',
            'python oracle.py > replay/v0.txt', 'python experiment.py --out replay', 'python figure.py replay',
            compare('evidence', 'v0.txt frames.json summary.json conditions.csv damage-atlas.png')],
    'P02': [UNIT, 'python heat_compass.py study --output replay', 'python verify.py replay',
            'python v0_symbol.py > replay/v0_symbol.csv',
            compare('results', 'convergence.csv equal_radius.csv stability.csv v0_symbol.csv heat-compass.png')],
    'P03': [UNIT, 'python exact_check.py > replay/v0-exact.txt', 'python drift.py experiment --out replay',
            'python drift.py analyze examples/delayed-abba.csv --sigma 1 > replay/analyzed-example.json',
            compare('evidence', 'conditions.csv readings.csv timing-sweep.csv timing-sweep.svg summary.json v0-exact.txt analyzed-example.json')],
    'P04': [UNIT, 'python unseen_mass.py run --out replay', 'python sensitivity.py --out replay/sensitivity.csv',
            'python unseen_mass.py sample > replay/example.txt',
            'python plot.py replay/conditions.csv replay/errors.png',
            compare('evidence', 'trials.csv conditions.csv decisions.csv sensitivity.csv errors.png example.txt')],
    'P05': [SUBDIR_UNIT, 'python verify_demo.py',
            'python cueproof.py plan examples/edit-export.vtt -o replay/review.json',
            'python cueproof.py apply examples/edit-export.vtt replay/review.json -o replay/approved.vtt',
            'python cueproof.py check replay/approved.vtt', 'cmp examples/two-speakers.vtt replay/approved.vtt'],
    'P06': [UNIT, 'python ambi_order.py scan examples/linecheck-fuma.wav --from fuma',
            'python ambi_order.py convert examples/linecheck-fuma.wav replay/ambix.wav --from fuma --to ambix',
            'python ambi_order.py audit examples/linecheck-fuma.wav replay/ambix.wav --from fuma',
            'cmp examples/linecheck-ambix.wav replay/ambix.wav', 'python evidence/roundtrip.py'],
    'P07': [SUBDIR_UNIT, 'python ham_lantern.py inspect examples/harbor.iff',
            'python ham_lantern.py trace examples/harbor.iff 82 40',
            'python ham_lantern.py export examples/harbor.iff replay/view.png',
            'python evidence/compare.py'],
    'P08': [SUBDIR_UNIT, 'python variation_press.py build examples/lesson.pgn replay/book',
            'python variation_press.py verify examples/lesson.pgn replay/book',
            'python variation_press.py trace examples/lesson.pgn replay/book g001-v003', 'python evidence/tree_check.py'],
    'P09': ['node tests/engine.mjs > replay/engine.json',
            """node --input-type=module -e "import fs from 'node:fs'; import assert from 'node:assert/strict'; import {decode, encode} from './game.mjs'; const {archive, ends, scoring}=JSON.parse(fs.readFileSync('replay/engine.json')); assert.deepEqual(encode(decode(archive)), archive); assert.equal(ends.length,2); console.log(scoring, 'ends:', ends.length, 'replayed shots:', archive.shots.length);" """],
    'P10': ['python tests/oracle.py',
            'python verify.py evidence/trump-win.json evidence/trump-loss.json evidence/nt-win.json evidence/nt-loss.json'],
    'P11': ['node tests/model.test.mjs', 'python tests/spike.py', 'python tests/browser.py'],
    'P12': ['python tests/spike.py', 'node tools/layout_manifest.mjs > replay/layout.json',
            'cmp tools/layout-sha256.json replay/layout.json',
            'python tools/read_print.py examples/headland.print.html replay/proof',
            'python tools/trim_study.py examples/headland.print.html > replay/trim.csv',
            'cmp evidence/trim.csv replay/trim.csv'],
    'P13': [UNIT, 'python foundry.py explain examples/cascade.jf',
            'python foundry.py asm examples/countdown.jf -o replay/countdown.jfb',
            'python foundry.py dis replay/countdown.jfb', 'python foundry.py run replay/countdown.jfb',
            'python experiment.py --check'],
    'P14': ['python -m unittest -v test_sheet differential', 'python sheet.py examples/switch.json',
            'python differential.py --seeds 64 --edits 75', 'python footprint.py'],
    'P15': [UNIT, 'python cellar.py train --model replay/model.json',
            'python cellar.py predict --model replay/model.json --row 26',
            'python cellar.py audit --model replay/model.json --row 26 --target 3 --out replay/report.json',
            'python check_sweep.py --model replay/model.json --out replay/sweep'],
    'P16': ['python verify.py',
            'ffprobe -v error -show_entries stream=codec_name,channels,sample_rate,duration -of json media/graphite-quartet.flac'],
}

PACKAGES = {
    'P01': ['matplotlib'], 'P02': ['numpy', 'matplotlib'], 'P03': ['matplotlib'],
    'P04': ['matplotlib'], 'P07': ['Pillow'], 'P11': ['Pillow', 'playwright'],
    'P12': ['Pillow'], 'P15': ['numpy', 'scipy', 'scikit-learn'], 'P16': ['numpy', 'scipy'],
}
SYSTEM_TOOLS = {
    'P07': ['ffmpeg'], 'P09': ['node'], 'P10': ['node'],
    'P11': ['node', 'chromium'], 'P12': ['node'], 'P16': ['ffmpeg', 'ffprobe'],
}


BATCH_SUFFIX = '--a77c75db--'


def git(repo, *args):
    return subprocess.check_output(['git', *args], cwd=repo, text=True).strip()


def tool_version(name, executable=None):
    tool = executable or name
    if not shutil.which(tool):
        return 'missing'
    result = subprocess.run([tool, '-version' if name in ('ffmpeg', 'ffprobe') else '--version'],
                            capture_output=True, text=True)
    lines = (result.stdout or result.stderr).splitlines()
    return lines[0] if lines else f'exit {result.returncode}'


def environment(slot):
    info = {'os': platform.system(), 'machine': platform.machine(), 'python': platform.python_version(),
            'git': tool_version('git')}
    for package in PACKAGES.get(slot, []):
        try:
            info[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            info[package] = 'missing'
    for name in SYSTEM_TOOLS.get(slot, []):
        executable = os.environ.get('CHROMIUM') if name == 'chromium' else None
        info[name] = tool_version(name, executable)
    return info


def excerpt(raw, project, root, repo):
    clean = raw.replace(str(project) + '/', '').replace(sys.executable, 'python')
    aliases = [(project, '<project>'), (root / 'tmp', '<tmp>'), (root, '<archive>'),
               (repo.resolve(), '<repo>'), (Path(sys.prefix), '<python>'),
               (Path(sys.base_prefix), '<python>'), (Path.home(), '<home>'),
               (Path(tempfile.gettempdir()), '<tmp>')]
    for path, name in sorted(aliases, key=lambda pair: len(str(pair[0])), reverse=True):
        if path != Path(path.anchor):
            clean = clean.replace(str(path) + '/', name + '/')
    clean = clean.strip()
    if len(clean) > 2700:
        return clean[:1100] + '\n[…]\n' + clean[-1500:]
    return clean


def acceptance(repo, sha, project_path, slot):
    with tempfile.TemporaryDirectory(prefix='batch-acceptance-') as temp:
        root = Path(temp)
        bundle = root / 'project.tar'
        with bundle.open('wb') as target:
            subprocess.run(['git', 'archive', sha, '--', project_path], cwd=repo, stdout=target, check=True)
        with tarfile.open(bundle) as archive:
            archive.extractall(root, filter='data')
        project = root / project_path
        (project/'replay').mkdir()
        (root/'tmp').mkdir()
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1',
                   OPENBLAS_NUM_THREADS='1', MPLCONFIGDIR=str(root/'mpl'), MPLBACKEND='Agg',
                   XDG_CACHE_HOME=str(root/'cache'), TMPDIR=str(root/'tmp'))
        # Expose this interpreter to all documented 'python' commands, including child processes.
        env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env['PATH']
        chromium = os.environ.get('CHROMIUM') or shutil.which('chromium')
        if chromium:
            env['CHROMIUM'] = chromium
        commands = []
        for cmd in RECIPES[slot]:
            proc = subprocess.run(['sh', '-ec', cmd], cwd=project, env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            commands.append({'command': cmd.strip(), 'exit_code': proc.returncode,
                             'output': excerpt(proc.stdout, project, root, repo)})
            if proc.returncode:
                break
        artifacts = {}
        for path in sorted((project/'replay').rglob('*')):
            if path.is_file():
                artifacts[path.relative_to(project).as_posix()] = {
                    'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        return {'slot': slot, 'source_commit': sha, 'project': project_path,
                'source_tree': git(repo, 'rev-parse', f'{sha}:{project_path}'),
                'utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'kind': 'batch delivery acceptance', 'environment': environment(slot),
                'setup': {'source': 'git archive <source_commit> -- <project>', 'cwd': project_path,
                          'output_directory': 'replay', 'python_no_user_site': True, 'blas_threads': 1,
                          'matplotlib_backend': 'Agg', 'caches': 'fresh temporary directory'},
                'commands': commands, 'artifacts': artifacts,
                'passed': len(commands) == len(RECIPES[slot]) and all(c['exit_code'] == 0 for c in commands)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, default=Path('.'))
    ap.add_argument('--rev', required=True)
    ap.add_argument('--out', type=Path, default=Path('acceptance'))
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('slots', nargs='*', metavar='Pnn')
    args = ap.parse_args()
    if args.jobs < 1:
        ap.error('--jobs must be positive')
    slots = list(dict.fromkeys(args.slots or list(RECIPES)))
    if set(slots) - RECIPES.keys():
        ap.error('unknown slot')
    sha = git(args.repo, 'rev-parse', '--verify', '--end-of-options', args.rev+'^{commit}')
    projects = git(args.repo, 'ls-tree', '--name-only', sha+':projects').splitlines()
    paths = {}
    for slot in slots:
        matches = [p for p in projects if p.endswith(BATCH_SUFFIX + slot.lower())]
        if len(matches) != 1:
            ap.error(f'{slot} has {len(matches)} matching project directories at {sha}')
        paths[slot] = 'projects/'+matches[0]
    args.out.mkdir(parents=True, exist_ok=True)
    def run_slot(slot):
        report = acceptance(args.repo, sha, paths[slot], slot)
        dest = args.out/(slot+'.json')
        with tempfile.NamedTemporaryFile('w', dir=args.out, delete=False, encoding='utf8') as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
        Path(handle.name).replace(dest)
        print(f"{slot} {'PASS' if report['passed'] else 'FAIL'} {len(report['commands'])} commands", flush=True)
        return report['passed']
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        passed = list(pool.map(run_slot, slots))
    return 0 if all(passed) else 1


if __name__ == '__main__':
    raise SystemExit(main())
