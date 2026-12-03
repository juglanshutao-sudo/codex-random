"""Enumerate latent integer completions for every three-person observation multiset."""
import itertools,sys
from pathlib import Path
from fractions import Fraction
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from bounds import identify
cases=completions=medians=0
types=list(itertools.product(range(3),'EC'))
for obs in itertools.combinations_with_replacement(types,3):
    samples=list(itertools.product(*[[x] if s=='C' else range(x,5) for x,s in obs]))
    mset={sorted(cs)[1] for cs in samples}; expected=identify(obs,horizon=3)
    assert min(mset)==expected['median_lower']
    upper=expected['median_upper'];assert max(mset)==(4 if upper is None else upper)
    assert set(range(min(mset),max(mset)+1))==mset
    for m in sorted(mset):
        witness=identify(obs,3,m)['witnesses']
        assert sorted(r['C_target'] for r in witness)[1]==m
        assert [(min(r['T_target'],r['C_target']),'E' if r['T_target']<=r['C_target'] else 'C') for r in witness]==list(obs)
        medians+=1
    for row in expected['survival']:
        tails=[Fraction(sum(c>row['time'] for c in cs),3) for cs in samples]
        assert (min(tails),max(tails))==(row['G_min'],row['G_max'])
    completions+=len(samples);cases+=1
print('three-person observation tables',cases,'explicit latent completions',completions,'median witness verifications',medians)
