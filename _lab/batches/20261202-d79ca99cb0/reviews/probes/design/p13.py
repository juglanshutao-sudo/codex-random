"""Analyze independent term systems and replay authentic legacy certificates, bound-limited decisions and tampered counterexamples."""
import subprocess, json
from pathlib import Path
import sys
root, out, fixtures = map(Path, sys.argv[1:4])
stage = sys.argv[4]

def cmd(*args):
    return subprocess.run([sys.executable, str(root / 'fork_normal.py'), *map(str, args)], cwd=out, text=True, capture_output=True)

def run_case(name, src, expected, *args):
    rules = out / (name + '.trs')
    rules.write_text(src)
    proof = out / (name + '.json')
    res = cmd('analyze', rules, '--proof', proof, *args)
    assert res.returncode == 0, (res.stdout, res.stderr)
    cert = json.loads(proof.read_text())
    assert cert['verdict'] == expected, (name, cert)
    replay = cmd('verify', rules, proof)
    assert replay.returncode == 0, (name, replay.stderr)
    print(name, res.stdout.splitlines()[0], replay.stdout.strip())
    return (rules, proof, cert)
join = 'whole: packet(mark(?v)) -> end(?v)\ninner: mark(?x) -> tag(?x)\nstep: packet(tag(?n)) -> mid(?n)\nfinish: mid(?w) -> end(?w)\n'
rules, path, cert = run_case('diamond', join, 'locally-confluent', '--depth', 2, '--states', 3)
run_case('depth-one', join, 'unknown', '--depth', 1)
run_case('states-two', join, 'unknown', '--states', 2)
run_case('distinct', 'left: bell -> bronze\nright: bell -> gold\n', 'nonconfluent', '--depth', 0, '--states', 1)
run_case('loops', 'left: exit -> a\nright: exit -> b\nstayA: a -> a\nstayB: b -> b\n', 'unknown' if stage == 'v1' else 'nonconfluent')
run_case('no-overlap', 'r: cut(?a,?a) -> ?a\n', 'locally-confluent', '--depth', 0, '--states', 1)
run_case('identity', 'r: snap(?v) -> ?v\ns: snap(?n) -> ?n\n', 'locally-confluent', '--depth', 0, '--states', 1)

def bad(name, payload, expected=2):
    file = out / (name + '.json')
    file.write_text(payload)
    r = cmd('verify', rules, file)
    print(name, r.returncode, r.stdout.strip() or r.stderr.strip())
    assert r.returncode == expected
entry = cert['forks'][0]['result']['paths'][1][0]
entry['result'] = 'fake'
bad('wrong-end', json.dumps(cert))
del cert['forks'][0]
bad('missing-peak', json.dumps(cert))
fresh = path.read_text()
bad('duplicate-verdict', fresh.replace('"verdict":', '"verdict":"nonconfluent","verdict":'), 0 if stage == 'v1' else 2)
invalid = out / 'invalid.trs'
invalid.write_text('i: add(?x) -> value(?y)')
print('unbound RHS', cmd('analyze', invalid).stderr.strip())
assert cmd('analyze', invalid).returncode == 2
assert cmd('analyze', rules, '--states', 0).returncode == 2
assert cmd('analyze', rules, '--depth', -1).returncode == 2
assert cmd('analyze', rules, '--proof', rules).returncode == 2
assert rules.read_text() == join
print('invalid bounds, source overwrite protected')
import copy
orig = fixtures
for n in ['diamond', 'distinct', 'depth-one', 'loops']:
    r = cmd('verify', orig / (n + '.trs'), orig / (n + '.json'))
    assert r.returncode == 0, (n, r.stderr)
    print('original V1', n, r.stdout.strip())
r = cmd('verify', orig / 'diamond.trs', orig / 'duplicate-verdict.json')
if stage == 'v1':
    assert r.returncode == 0
    print('V1 accepts conflicting verdicts:', r.stdout.strip())
    sys.exit(0)
assert r.returncode == 2 and 'duplicate' in r.stderr
print('original failed counterexample now rejected:', r.stderr.strip())
src = 'first: origin -> lens(leftA)\nsecond: origin -> lens(rightA)\nla: leftA -> leftB\nlb: leftB -> leftC\nlc: leftC -> leftA\nra: rightA -> rightB\nrb: rightB -> rightC\nrc: rightC -> rightD\nrd: rightD -> rightA\n'
rules, p, cert = run_case('cycle3-4', src, 'nonconfluent', '--depth', 3, '--states', 4)
entry = cert['forks'][0]['result']
assert entry['status'] == 'disjoint-closed-sets'
assert [len(f) for f in entry['sets']] == [3, 4]
print('nested closed sets sizes', *[len(f) for f in entry['sets']], 'non-root step position', entry['sets'][1][1]['position'])
assert entry['sets'][1][1]['position'] == [1]
for mode, value in [('depth', 2), ('states', 3)]:
    run_case('limited-' + mode, src, 'unknown', '--' + mode, value)
for name, edit in [('missing-exit', lambda c: c['forks'][0]['result']['sets'][1].pop()), ('wrong-parent', lambda c: c['forks'][0]['result']['sets'][0][1].update(parent=1)), ('legacy-spoof', lambda c: c.update(format='fork-normal/1')), ('wrong-ancestor', lambda c: c['forks'][0]['result']['sets'][1][2].update(position=[]))]:
    mutated = copy.deepcopy(cert)
    edit(mutated)
    bad(name, json.dumps(mutated))
bad('nested-duplicate', json.dumps(cert).replace('"parent": 0', '"parent": 86, "p\\u0061rent": 0', 1))
r = cmd('analyze', rules, '--states', 3)
assert 'unknown' in r.stdout
openrules = out / 'joined-cycle.trs'
openrules.write_text(src + 'leftExit: leftB -> hub\nrightExit: rightC -> hub\n')
op = out / 'joined-cycle.json'
assert cmd('analyze', openrules, '--proof', op).returncode == 0
first = json.loads(op.read_text())['forks'][0]['result']
assert first['status'] == 'joined', first
assert cmd('verify', openrules, op).returncode == 0
print('original fork gained reachable common exit and now joins')
