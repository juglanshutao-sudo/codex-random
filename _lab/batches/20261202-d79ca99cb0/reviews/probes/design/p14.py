"""Check original and corrupted interval inputs; compare 48 networks against an independent endpoint oracle and replay proof/core certificates."""
from pathlib import Path
import subprocess, json, random, itertools
import sys
root, out, fixtures = map(Path, sys.argv[1:4])
stage = sys.argv[4]

def call(*args, code=0):
    raw = subprocess.run([sys.executable, str(root / 'court.py'), *map(str, args)], text=True, capture_output=True)
    if raw.returncode != code:
        raise AssertionError((raw.returncode, raw.stderr, raw.stdout[:800], args))
    return json.loads(raw.stdout) if raw.stdout else raw.stderr

def save(name, value):
    p = out / (name + '.json')
    p.write_text(json.dumps(value))
    return p

def row(id, a, b, *rel):
    return dict(id=id, left=a, right=b, allow=list(rel))
names = ['prep', 'run', 'cool']
doc = {'intervals': names, 'constraints': [row('R1', 'run', 'prep', 'mi'), row('R2', 'run', 'cool', 'm'), row('R3', 'prep', 'cool', 'p', 'o')]}
net = save('own', doc)
pairs = call('close', net)['pairs']
assert pairs[-2]['allow'] == ['p'], pairs
model = call('solve', net, '--budget', 1)
assert model['status'] == 'sat' and model['search']['nodes'] == 1
witness = save('witness', model)
valid = call('verify', net, witness)
assert valid['valid'] and [r['observed'] for r in valid['claims']] == ['mi', 'm', 'p']
model['model']['cool'] = [1, 2]
bad = call('verify', net, save('broken', model), code=1)
assert {r['id'] for r in bad['claims'] if not r['valid']} == {'R2', 'R3'}
model['model']['cool'] = [True, 2]
assert 'integer' in call('verify', net, save('typeerr', model), code=2)
print('chain closure p, correct inverse direction, rank witness verified, corrupted model failed R2/R3, bool endpoint rejected')
assert call('solve', net, '--budget', 0, code=3)['status'] == 'unknown'
cycle = save('negative', {'intervals': names, 'constraints': [row('one', 'prep', 'run', 'p'), row('two', 'run', 'cool', 'p'), row('three', 'cool', 'prep', 'p')]})
impossible = call('solve', cycle, '--budget', 0, code=1)
assert impossible['conflict']['kind'] == 'empty_path'
trap = root / 'examples/closed-trap.json'
assert call('close', trap)['status'] == 'path_consistent'
for limit in (0, 1, 19, 20, 21):
    result = call('solve', trap, '--budget', limit, code=3 if limit < 21 else 1)
    print('trap', limit, result['status'], result['search'])
    assert result['search']['nodes'] == limit

def rel(x, y):
    a, b = x
    c, d = y
    if b < c:
        return 'p'
    if b == c:
        return 'm'
    if a < c < b < d:
        return 'o'
    if a == c and b < d:
        return 's'
    if c < a and b < d:
        return 'd'
    if c < a and b == d:
        return 'f'
    if a == c and b == d:
        return 'eq'
    return {'m': 'mi', 'p': 'pi', 'o': 'oi', 's': 'si', 'd': 'di', 'f': 'fi'}[rel(y, x)]
spans = list(itertools.combinations(range(6), 2))
pairs3 = list(itertools.combinations(range(3), 2))
triples = {tuple((rel(s[i], s[j]) for i, j in pairs3)) for s in itertools.product(spans, repeat=3)}
rng = random.Random(170291)
atoms = sorted({x for v in triples for x in v})
numsat = 0
for i in range(48):
    lets = [rng.sample(atoms, rng.randrange(1, 5)) for _ in range(3)]
    sat = any((all((r in a for r, a in zip(t, lets))) for t in triples))
    doc = {'intervals': names, 'constraints': [row(str(ix), names[j], names[k], *lets[ix]) for ix, (j, k) in enumerate(pairs3)]}
    p = save(f'case-{i}', doc)
    solve = call('solve', p, code=0 if sat else 1)
    assert (solve['status'] == 'sat') == sat
    if sat:
        actual = tuple((rel(solve['model'][names[j]], solve['model'][names[k]]) for j, k in pairs3))
        assert all((r in allows for r, allows in zip(actual, lets)))
        numsat += 1
print('48 independent random disjunctive networks, finite endpoint oracle distinct signatures', len(triples), 'sat', numsat, 'unsat', 48 - numsat)
for size, code in ((0, 2), (1, 0), (32, 0), (33, 2)):
    test = save(f'size-{size}', dict(intervals=[f'I{i}' for i in range(size)], constraints=[]))
    call('solve', test, code=code)
assert call('compose', 'm', 'm') == {'allow': ['p']}
assert 'nonnegative' in call('solve', net, '--budget', -1, code=2)
before = net.read_bytes()
assert 'differ' in call('close', net, '-o', net, code=2) and net.read_bytes() == before
print('0/1/32/33 intervals boundaries, meet-compose-meet, negative budget and write protection OK')
import copy, hashlib
v1 = fixtures
assert call('verify', v1 / 'own.json', v1 / 'witness.json')['valid']
assert call('verify', v1 / 'own.json', v1 / 'broken.json', code=1)['valid'] == False
assert call('solve', v1 / 'negative.json', '--budget', 0, code=1)['status'] == 'unsat'
if stage == 'v1':
    sys.exit(0)
assert call('prove', trap, '--budget', 14, code=3)['status'] == 'unknown'
proof = call('prove', trap, '--budget', 15, code=1)
p = save('trap-proof', proof)
test = call('check-proof', trap, p)
assert test == {'valid': True, 'nodes': 15, 'contradictions': 8}, test
print('trap search proof budget 14→unknown, 15→unsat and check-proof verified', test)

def flip(name, obj, kind, where, network):
    c = copy.deepcopy(obj)
    where(c)
    r = call(kind, network, save(name, c), code=1)
    assert r['valid'] == False, r
    print('tamper', name, r)
flip('truncated', proof, 'check-proof', lambda v: v['certificate']['nodes'].pop(), trap)
flip('wrong-source', proof, 'check-proof', lambda v: next((n for n in v['certificate']['nodes'] if 'cycle' in n))['cycle'][0].__setitem__(2, 'row-never-entered'), trap)
flip('wrong-digest', proof, 'check-proof', lambda v: v['certificate'].update(network_sha256='0' * 64), trap)
ours = json.loads((v1 / 'negative.json').read_text())
ours['intervals'].append('旁证')
ours['constraints'].append(row('独立来源', '旁证', 'prep', 'm', 'p', 'o', 'eq'))
data = save('audited-cycle', ours)
baseline = call('prove', data, code=1)
cert = save('own-proof', baseline)
print('independent proof', call('check-proof', data, cert))
cor = call('core', data, '--proof', cert, '--budget', 0, '--reduce-budget', 100, code=1)
cp = save('own-core', cor)
outcome = call('check-core', data, cp)
assert set(outcome['claim_ids']) == {'one', 'two', 'three'} and outcome['verified_necessity'] == 3 and (outcome['minimality'] == 'irreducible')
print('independent core with complete necessity:', outcome, cor['reduction'])
zero = call('core', data, '--proof', cert, '--budget', 0, '--reduce-budget', 0, code=1)
zp = save('zero-core', zero)
z = call('check-core', data, zp)
assert z['valid'] and len(z['unresolved']) == 3 and (z['verified_necessity'] == 0) and (zero['reduction']['nodes'] == 0)
print('unresolved core without claiming minimality', z)
for deleted, model in cor['core']['necessity_witnesses'].items():
    remaining = [x for x in cor['core']['network']['constraints'] if x['id'] != deleted]
    assert all((rel(model[row['left']], model[row['right']]) in row['allow'] for row in remaining))
    origrow = next((row for row in ours['constraints'] if row['id'] == deleted))
    assert rel(model[origrow['left']], model[origrow['right']]) not in origrow['allow']
print('independent comparison verified three removal witnesses')
flip('modified-row', cor, 'check-core', lambda v: v['core']['network']['constraints'][0].update(allow=['p', 'm']), data)
flip('altered-model', cor, 'check-core', lambda v: v['core']['necessity_witnesses']['one'].update({n: [0, 1] for n in ours['intervals']}), data)
flip('false-minimal', zero, 'check-core', lambda v: v['core'].update(minimality='irreducible', unresolved=[]), data)
changed = copy.deepcopy(ours)
changed['constraints'][-1]['allow'] = ['eq']
alter = save('changed-source', changed)
different = call('check-core', alter, cp, code=1)
assert not different['valid']
print('even uncited source-row edits invalidate binding', different)
dig = hashlib.sha256(json.dumps(ours, ensure_ascii=True, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
assert dig == cor['core']['source_sha256'] == baseline['certificate']['network_sha256']
print('independently recomputed source SHA256', dig)
