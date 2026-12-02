"""Repeatable V1 validation. Run from any working directory with Python 3.10+."""
import itertools
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from census import InputError, analyze
from verify_plateau import balanced, run as check_plateaus
from verify_precision import run as check_precision

ROOT=Path(__file__).resolve().parent
def sample(name):
    return json.loads((ROOT/'examples'/name).read_text())


def checked_invalid(doc,fragment):
    try:
        analyze(doc)
    except InputError as exc:
        assert fragment in str(exc),(exc,fragment)
    else:
        raise AssertionError(fragment)


def run():
    cross=sample('cross.json')
    assert len(analyze(cross)['candidates'])==8
    assert analyze(sample('angle-error.json'))['stop']=='geometry'
    minimum=analyze(sample('minimum.json'))
    assert minimum['vertices'][0]['opposite_pairs']==[[0,1]] and minimum['status']=='contradiction'
    wrap=analyze(dict(sectors_deg=[90,120,90,60]))
    assert wrap['vertices'][0]['opposite_pairs']==[[3,0]]
    assert analyze(dict(sectors_deg=[120]*3))['status']=='contradiction'
    assert analyze(dict(sectors_deg=[180,180]))['candidates']==['MM','VV']
    print('Geometry: cross, residual, cyclic minima, odd degree, and straight two-ray vertex passed.')
    doc=sample('pair.fold')
    pair=analyze(doc,cap=128)
    assert len(pair['candidates'])==32 and pair['complete'] and pair['nodes']==63
    c=analyze(sample('pair-conflict.fold'))
    assert c['status']=='contradiction' and c['first_rejection']['deductions'][0]['edge']==0
    assert analyze(doc,cap=3)['complete'] is False
    assert analyze(doc,budget=1)['status']=='undetermined'
    print('Shared pair: 32 solutions / 63 nodes. Opposed shared edge: 0 / 1. Both truncation modes passed.')
    oracle=[]
    for bits in itertools.product('MV',repeat=7):
        if abs(bits[:4].count('M')-bits[:4].count('V'))==2 and abs((bits[:1]+bits[4:]).count('M')-(bits[:1]+bits[4:]).count('V'))==2:
            oracle.append(''.join(bits)+'B'*10)
    rng=random.Random(7841)
    for i in range(100):
        partial='U'*7 if i==0 else ''.join(rng.choice('UMV') for _ in range(7))
        d=dict(doc,edges_assignment=list(partial+'B'*10))
        expected={s for s in oracle if all(x=='U' or x==y for x,y in zip(partial,s))}
        r=analyze(d,cap=128)
        assert r['complete'] and set(r['candidates'])==expected,(i,partial)
    print('Oracle: all 128 complete assignments, 100 seeded partial pair patterns; exact candidate sets match.')
    for _ in range(50):
        # Alternate triples each summing to 180° by construction.
        half1=sorted(rng.sample(range(1,180),2))
        half2=sorted(rng.sample(range(1,180),2))
        angles=[v for pair in zip([half1[0],half1[1]-half1[0],180-half1[1]],
                                  [half2[0],half2[1]-half2[0],180-half2[1]]) for v in pair]
        expected=set()
        for bits in itertools.product('MV',repeat=6):
            if bits.count('M') not in (2,4): continue
            if balanced(angles,bits):
                expected.add(''.join(bits))
        assert set(analyze(dict(sectors_deg=angles),cap=128)['candidates'])==expected
    print('Oracle: 50 seeded six-sector fans × 64 full assignments; exact sets match.')
    checked_invalid(dict(sectors_deg=[179,180]),'sum')
    checked_invalid(dict(sectors_deg=[float('nan'),90]),'finite')
    checked_invalid(dict(doc,edges_assignment=['X']*17),'supported')
    checked_invalid(dict(doc,edges_vertices=doc['edges_vertices']+[[1,0]]),'duplicate')
    checked_invalid(dict(doc,vertices_coords=doc['vertices_coords']+[[1,1]]),'duplicate')
    checked_invalid(dict(doc,edges_assignment=['U']*17),'boundary loops')
    checked_invalid(dict(doc,edges_vertices=doc['edges_vertices']+[[2,7]],edges_assignment=doc['edges_assignment']+['U']),'intersect')
    checked_invalid(dict(doc,edges_vertices=doc['edges_vertices']+[[0,6]],edges_assignment=doc['edges_assignment']+['U']),'overlap')
    square=dict(vertices_coords=[[0,0],[3,0],[3,3],[0,3]],edges_vertices=[[0,1],[1,2],[2,3],[3,0],[0,2]],edges_assignment=list('BBBBU'))
    nr=analyze(square)
    assert nr['status']=='no-interior-vertices' and nr['unconstrained_unknown_edges']==[4]
    checked_invalid(dict(square,vertices_coords=square['vertices_coords']+[[5,5]],edges_vertices=square['edges_vertices']+[[2,4]],edges_assignment=list('BBBBUU')),'outside')
    print('Import: malformed geometry, labels, overlap, intersection, exterior edge, boundary-only scope passed.')
    with tempfile.TemporaryDirectory() as temp:
        out=Path(temp)/'assigned.fold'
        cmd=[sys.executable,str(ROOT/'census.py'),str(ROOT/'examples/pair.fold'),'--cap','2','--index','1','--export',str(out),'--json']
        proc=subprocess.run(cmd,capture_output=True,check=True)
        expected=json.loads(proc.stdout)['candidates'][1]
        assert analyze(json.loads(out.read_text()))['candidates']==[expected]
        assert subprocess.run(cmd,capture_output=True).returncode==2
        proc=subprocess.run([sys.executable,str(ROOT/'census.py'),'-'],input=b'{',capture_output=True)
        assert proc.returncode==2 and b'crease-census:' in proc.stderr
    print('CLI: indexed export, re-import, overwrite protection, malformed stdin passed.')


if __name__=='__main__':
    run()
    check_precision()
    check_plateaus()
