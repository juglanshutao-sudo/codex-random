"""Build and play the recovered level, then bind each verification to the same source."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence'


def sha(path):
    with path.open('rb') as stream:
        result = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
        return result.hexdigest()


def read_record(relative):
    return json.loads((ROOT / relative).read_text(encoding='utf-8'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def command(label, *args):
    path = EVIDENCE / (label + '.log')
    print('Running', label, flush=True)
    env = dict(os.environ, MILIASTRA_ALLOW_LIVE_WRITE='0', PYTHONUTF8='1')
    with path.open('wb') as out:
        result = subprocess.run(args, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT, env=env)
    if result.returncode:
        raise RuntimeError(path.read_text(encoding='utf-8', errors='replace')[-3000:])


def inputs():
    files = [p for folder in ('src','scripts','tests','config','spec') for p in (ROOT / folder).rglob('*')
             if p.is_file() and '__pycache__' not in p.parts]
    files.extend(ROOT / name for name in ('assets/project.save.json','exports/element-flight.lua',
                                          'package.json','package-lock.json'))
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(files)}


def signed_file(path, expected):
    file = (ROOT / path).resolve()
    require(file.is_relative_to(ROOT) and file.is_file(), f'Missing artifact: {path}')
    require(sha(file) == expected, f'Artifact has changed: {path}')
    return file.stat().st_size


def bind(fingerprints):
    sim = read_record('evidence/simulator-report.json')
    gil = read_record('exports/candidate-build.json')
    expected = fingerprints['assets/project.save.json']
    require(sim['status'] == 'passed' and sim['source']['sha256'] == expected, 'Simulator version mismatch')
    require(gil['source_project_sha256'] == expected, 'Candidate was built from another project')
    require(gil['lua_sha256'] == fingerprints['exports/element-flight.lua'], 'Candidate Lua mismatch')
    require(gil['verification']['lua_byte_readback'] and gil['verification']['nested_layer_order_readback'],
            'GIL code or UI hierarchy could not be read back')
    signed_file(gil['file'],gil['sha256'])
    for item in [*sim['screenshots'],sim['gia'],sim['archive']]:
        signed_file(item['path'],item['sha256'])
    unit = (EVIDENCE/'lua-rules.log').read_text(encoding='utf-8')
    count = re.search(r'(?:#|ℹ) pass (\d+)\s', unit)
    require(count and int(count[1]) > 0 and re.search(r'(?:#|ℹ) fail 0\s',unit), 'Missing real rules test counts')
    raw = {'recorded_at':datetime.now(timezone.utc).isoformat(),'reconstructed':True,
           'files':fingerprints,'candidate':{'path':gil['file'],'sha256':gil['sha256'],'bytes':gil['bytes']},
           'rule_tests':int(count[1]),'simulator_checks':len(sim['checks']),'simulator_requests':sim['mcpRequestCount'],
           'screenshots':sim['screenshots'],'victory':sim['victory'],'source_sha256':expected,
           'validation':{'static_and_rules':'passed','simulator':'passed','gil_readback':'passed',
                         'official_editor':'not_run','windows_playtest':'not_run','published':'no'},
           'release_eligible':False}
    final = EVIDENCE / 'verification.json'
    tmp = final.with_suffix('.tmp')
    tmp.write_text(json.dumps(raw,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(final)
    print(f"Verified {raw['rule_tests']} rules and {raw['simulator_checks']} simulator checks for {gil['file']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, help='Read-only source blank GIL')
    args = parser.parse_args()
    EVIDENCE.mkdir(exist_ok=True)
    command('build-game',sys.executable,'scripts/build-game.py')
    previous = inputs()
    command('lua-rules','node','--test','tests/game.test.mjs')
    command('verify-simulator','node','scripts/simulator-verify.mjs')
    extra = ['--base', str(args.base.resolve())] if args.base else []
    command('verify-gil','node','scripts/build-candidate.mjs',*extra)
    require(inputs() == previous, 'Source changed during validation, rerun')
    bind(previous)


if __name__ == '__main__':
    main()
