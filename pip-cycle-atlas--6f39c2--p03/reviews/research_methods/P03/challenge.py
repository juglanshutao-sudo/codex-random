# Independent integer census with no shared generator or graph routines.
import sys, itertools
from collections import Counter
sys.path.insert(0,sys.argv[1])
import atlas
num=states=triples=cycs=0
for d,m in [(2,7),(3,7),(3,9),(4,7),(4,9),(5,7)]:
  for distinct in [False,True]:
    dice_by_s={}
    gen=itertools.combinations if distinct else itertools.combinations_with_replacement
    for die in gen(range(1,m+1),d):
      dice_by_s.setdefault(sum(die),[]).append(die)
    for s,ds in dice_by_s.items():
      mat=[[sum((x>y)-(x<y) for x in a for y in b) for b in ds] for a in ds]
      hist=Counter()
      for i,j,k in itertools.combinations(range(len(ds)),3):
        e=(mat[i][j],mat[j][k],mat[k][i])
        triples+=1
        if min(e)>0 or max(e)<0:
          hist[str(min(map(abs,e)))]+=1
      a=atlas.solve(d,m,s,distinct)
      assert a['cycle_histogram']==dict(hist) and a['feasible_dice']==len(ds)
      num+=1
      states+=len(ds)
      cycs+=sum(hist.values())
print('parameter cells, summed designs, unordered triples, cycles',num,states,triples,cycs)
a=atlas.study()
for mode in (False,True):
  subset=[r for r in a['records'] if r['parameters']['distinct']==mode]
  print('distinct',mode,'triple-free cells',sum(not r['candidate_triples'] for r in subset),
        'passing cells given >=1 candidate triple',sum(r['best'] is not None and 9*r['best']['margin']>=r['parameters']['sides']**2 for r in subset),
        '/',sum(r['candidate_triples']>0 for r in subset))
