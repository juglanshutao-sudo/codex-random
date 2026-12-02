"""Independent reviewer inputs; writes only below this evidence directory."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = HERE / 'run'
WORK.mkdir(exist_ok=True)
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(HERE / 'tmp'))
commands = []

def run(name, args, code=0, *, cwd=ROOT, env=ENV, stdin=None):
    p = subprocess.run(list(map(str, args)), cwd=cwd, env=env, input=stdin,
                       capture_output=True, text=True, timeout=90)
    (HERE / (name + '.stdout.txt')).write_text(p.stdout)
    (HERE / (name + '.stderr.txt')).write_text(p.stderr)
    commands.append({'name': name, 'argv': list(map(str, args)), 'cwd': str(cwd),
                     'exit_code': p.returncode, 'expected_exit_code': code,
                     'stdout': name + '.stdout.txt', 'stderr': name + '.stderr.txt'})
    (HERE / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    assert p.returncode == code, (name, p.returncode, p.stdout[-3000:], p.stderr[-3000:])
    return p

def cli(name, args, code=0, stdin=None):
    return run(name, [sys.executable, '-B', '-m', 'borrow_lens', *args], code, stdin=stdin)

def case(name, source, status, code, extra=()):
    path = WORK / (name + '.own')
    path.write_text(source)
    result = cli(name, ['analyze', path, '--format', 'json', *extra], code)
    data = json.loads(result.stdout)
    assert data['status'] == status, (name, data['status'])
    assert not data['internal_unmatched_errors']
    return data

cli('help', ['--help'])
cli('last-use', ['analyze', 'examples/last_use.own', '--details'])
cli('lexical', ['analyze', 'examples/last_use.own', '--lifetime', 'lexical'], 1)
may = json.loads(cli('may-only', ['analyze', 'examples/may_only.own', '--format', 'json'], 1).stdout)
assert may['status'] == 'static_may_only' and not may['concrete']['witnesses'] and may['concrete']['complete']
loop = json.loads(cli('loop-witness', ['analyze', 'examples/loop_conflict.own', '--input', 'stop=false', '--format', 'json'], 1).stdout)
assert loop['concrete']['witnesses'][0]['diagnostic']['code'] == 'BL004'
unknown = json.loads(cli('budget', ['analyze', 'examples/safe_cycle.own', '--max-steps', '1', '--format', 'json'], 3).stdout)
assert unknown['status'] == 'inconclusive' and not unknown['concrete']['complete']
closed = json.loads(cli('closed-cycle', ['analyze', 'examples/safe_cycle.own', '--format', 'json']).stdout)
assert closed['concrete']['closed_cycles'] == 1

decl = 'owner x\nowner y\nref r\nentry start\nstart:\n'
# Reviewer invariant: an unreachable use cannot keep a loan live, but a syntactic
# successor use does, even when the concrete boolean branch cannot take it.
unreachable = case('unreachable-use', decl + 'new x\nborrow r = &x\nwrite x\nreturn\ndead:\nuse r\nreturn\n', 'accepted', 0)
syntactic = case('syntactic-future', 'owner x\nref r\nbool no = false\nentry start\nstart:\nnew x\nborrow r = &x\nwrite x\nbranch no ? use_it : done\nuse_it:\nuse r\nreturn\ndone:\nreturn\n', 'witnessed_error', 1)
assert syntactic['concrete']['witnesses'][0]['diagnostic']['code'] == 'BL004'
# Rebinding releases only its own old loan; its old owner's move is now legal.
case('rebind-and-move', decl + 'new x\nnew y\nborrow r = &mut x\nborrow r = &mut y\nwrite x\nwrite r\ndrop r\ndrop y\nmove y <- x\nuse y\nreturn\n', 'accepted', 0)
case('move-live-loan', decl + 'new x\nborrow r = &x\nmove y <- x\nuse r\nreturn\n', 'witnessed_error', 1)
case('move-after-last-use', decl + 'new x\nborrow r = &x\nuse r\nmove y <- x\nuse y\nreturn\n', 'accepted', 0)
case('drop-is-use', decl + 'new x\nborrow r = &x\nwrite x\ndrop r\nreturn\n', 'witnessed_error', 1)

source = WORK / 'parcel.own'
source.write_text('owner parcel\nowner inbox\nentry begin\nbegin:\nnew parcel\nmove inbox <- parcel\nuse parcel\nreturn\n')
report = WORK / 'parcel-report.json'
dot = WORK / 'parcel.dot'
wit = WORK / 'witnesses'
cli('export', ['analyze', source, '--format', 'json', '--output', report, '--dot', dot, '--witness-dir', wit, '--force'], 1)
assert json.loads(report.read_text())['status'] == 'witnessed_error'
assert 'digraph BorrowLens' in dot.read_text()
certificate = wit / 'W001.json'
replay = json.loads(cli('reopen-replay', ['replay', source, certificate, '--format', 'json', '--output', WORK / 'replayed.json', '--force']).stdout or (WORK / 'replayed.json').read_text())
assert replay['verified']
changed = WORK / 'edited.own'
changed.write_text(source.read_text() + '# reviewer source edit\n')
stale = cli('stale-witness', ['replay', changed, certificate, '--format', 'json'], 2)
assert 'hash differs' in stale.stdout
tamper = json.loads(certificate.read_text())
tamper['node_path'] = [999]
(WORK / 'tampered.json').write_text(json.dumps(tamper))
cli('tampered-witness', ['replay', source, WORK / 'tampered.json', '--format', 'json'], 2)
before = source.read_bytes()
cli('source-clobber', ['analyze', source, '--format', 'json', '--output', source, '--force'], 2)
assert source.read_bytes() == before
kept = report.read_bytes()
cli('export-clobber', ['analyze', source, '--output', report], 2)
assert report.read_bytes() == kept
cli('invalid-source', ['analyze', '-', '--format', 'json'], 2,
    stdin='owner x\nentry s\ns:\n  use missing\nreturn\n')
run('unit-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v'])

# Install from an isolated exact copy so build metadata never modifies source.
package = WORK / 'install-source'
package.mkdir(exist_ok=True)
for name in ('pyproject.toml', 'README.md', 'LICENSE'):
    shutil.copy2(ROOT / name, package / name)
shutil.copytree(ROOT / 'borrow_lens', package / 'borrow_lens', dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('__pycache__'))
target = WORK / 'installed'
if target.exists():
    shutil.rmtree(target)
run('offline-install', [sys.executable, '-B', '-m', 'pip', 'install', '--no-build-isolation', '--no-deps', '--no-compile', '--target', target, package])
installed_env = dict(ENV, PYTHONPATH=str(target))
run('installed-help', [target / 'bin/borrow-lens', '--help'], cwd=WORK, env=installed_env)
run('installed-analysis', [target / 'bin/borrow-lens', 'analyze', ROOT / 'examples/last_use.own'], cwd=WORK, env=installed_env)
shutil.rmtree(package)
shutil.rmtree(target)
(HERE / 'assertions.json').write_text(json.dumps({'all_assertions_passed': True,
    'independent_cases': ['unreachable-use', 'syntactic-future', 'rebind-and-move', 'move-live-loan', 'move-after-last-use', 'drop-is-use'],
    'commands_completed': len(commands), 'source_unchanged': hashlib.sha256(source.read_bytes()).hexdigest() == hashlib.sha256(before).hexdigest()}, indent=2) + '\n')
print(json.dumps({'commands': len(commands), 'all_assertions_passed': True}))
