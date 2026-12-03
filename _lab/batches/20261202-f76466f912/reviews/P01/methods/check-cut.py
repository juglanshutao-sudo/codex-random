"""Full deletion subsets compared to the flow cut on independent heterogeneous small designs."""
import itertools,random,sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from aftershock import cut_report
rng=random.Random(86701)
count=cuts=0
for repeat in range(45):
    t=list('ABCDE');b={f'b{i}':rng.sample(t,rng.randint(1,4)) for i in range(rng.randint(1,7))}
    report=cut_report(t,b,['A','E'],True)
    losses={tuple(c['pair']):99 for c in report['all_pair_certificates']}
    for size in range(len(b)+1):
        for removed in itertools.combinations(b,size):
            count+=1
            groups=[{v} for v in t]
            for name,vs in b.items():
                if name in removed:continue
                hit=[c for c in groups if set(vs)&c]
                groups=[c for c in groups if c not in hit]+[set().union(*hit)]
            for (u,v),old in losses.items():
                if all(not {u,v}<=c for c in groups):losses[u,v]=min(old,size)
    for c in report['all_pair_certificates']:
        assert losses[tuple(c['pair'])]==c['minimum_lost_blocks']
        cuts+=1
print('45 mixed-capacity designs, deletion subsets',count,'pair minima',cuts)
