"""Author-independent CLI acceptance for P13. Run from project root with the NIST gzip path."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from scipy.io import mmread
from scipy.sparse.csgraph import maximum_bipartite_matching

def run(path, *flags):
    return subprocess.run([sys.executable, '-B', 'run.py', str(path), *flags], capture_output=True)

def parsed(path):
    result = run(path, '--json')
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)

public = Path(sys.argv[1])
digest = hashlib.sha256(gzip.decompress(public.read_bytes())).hexdigest()
assert digest == '90681443b885c9b8781354fa6bfeab8ecb8c53f0f7a4a8961cc4469eb6e2a187'
original = mmread(public).tocsr()
original.eliminate_zeros()
rank = sum(maximum_bipartite_matching(original,perm_type='column') != -1)
result = parsed(public)
assert result['structural_rank'] == rank == 48
assert len(result['matching']) == len(set(c for _,c in result['matching'])) == len(set(r for r,_ in result['matching'])) == 48
for r,c in result['matching']:
    assert original[int(r[1:])-1,int(c[1:])-1] != 0
assert len(result['blocks']) == 1 and len(result['blocks'][0]['equations']) == 48
print(f'BCSSTK01: {original.shape}, nonzeros={original.nnz}, {rank} unique matched positions all verified in SciPy input')

with tempfile.TemporaryDirectory() as d:
    work = Path(d)
    data = dict(equations=['cold1','cold2','hot1','hot2','∅','x, y'],unknowns=['cold','hot','∅'],
                incidence=[['cold1','cold'],['cold2','cold'],['hot1','hot'],['hot2','hot']])
    path = work/'systems.json'
    path.write_text(json.dumps(data))
    first = parsed(path)
    assert {(tuple(x['equations']),tuple(x['unknowns']),x['deficiency']) for x in first['singular_components']['over']} == {
        (('cold1','cold2'),('cold',),1),(('hot1','hot2'),('hot',),1),(('∅',),(),1),(('x, y',),(),1)}
    assert first['singular_components']['under'][0]['unknowns'] == ['∅']
    text = run(path).stdout.decode()
    assert all(t in text for t in ('["∅"]','["x, y"]','变量 []'))
    path.write_text(json.dumps({k:list(reversed(v)) for k,v in data.items()}))
    assert parsed(path) == first
    print('Original two independent 2-by-1 Hall witnesses plus three isolated vertices: immutable under reversal; quoted names distinguish empty set.')
    good = b'%%MatrixMarket matrix coordinate complex hermitian\n2 2 2\n1 1 1 0\n2 1 0 3\n'
    cases = [('coordinate outside', 'bad.mtx',good.replace(b'2 1 0 3',b'3 1 0 3')),
             ('imaginary Hermitian diagonal','bad.mtx',good.replace(b'1 1 1 0',b'1 1 0 1')),
             ('broken JSON','bad.json',b'{"bad":'),
             ('early gzip EOF','bad.mtx.gz',gzip.compress(good)[:-8]),
             ('CRC mismatch','bad.mtx.gz',gzip.compress(good)[:-8]+b'\x00'*8),
             ('unreadable deflate data','bad.mtx.gz',gzip.compress(good)[:10]+b'\xff'+gzip.compress(good)[11:])]
    failures = []
    for name,fn,content in cases:
        f=work/fn
        f.write_bytes(content)
        out=run(f,'--json')
        print(f'{name}: exit {out.returncode}, stdout {len(out.stdout)}, traceback {b"Traceback" in out.stderr}')
        if out.stdout or out.returncode != 2 or b"Traceback" in out.stderr:
            failures.append(name)
    assert not failures, f'Unexpected error contract: {failures}'
