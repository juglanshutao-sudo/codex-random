"""Exhaustive small-ring checks against tiled runs and a conflict lower bound."""
from itertools import product, groupby
from core import repair, ring_runs
import json

def run():
    a = b = 0
    for n in range(1,6):
        for orig in product(range(1,5),repeat=n):
            out, changes = repair(orig)
            added = {c['end'] for c in changes}
            assert tuple(s for i,s in enumerate(out,1) if i not in added) == orig
            assert all((s-out[i-1])%2 for i,s in enumerate(out))
            assert len(changes) == sum((s-orig[i-1])%2==0 for i,s in enumerate(orig))
            a += 1
    for n in range(1,9):
        for bits in product((0,1),repeat=n):
            got = ring_runs(bits)
            if len(set(bits))==1:
                assert got == [(bits[0],0,None,True)]
            else:
                expected=[]
                pos=0
                for value,group in groupby(bits*3):
                    length=len(list(group))
                    if n<=pos<2*n:
                        expected.append((value,pos-n,length,pos-n+length>n))
                    pos+=length
                assert got==expected
            b += 1
    return dict(shaft_rings=a,binary_rings=b,result='pass')
if __name__=='__main__':
    print(json.dumps(run(),indent=2))
