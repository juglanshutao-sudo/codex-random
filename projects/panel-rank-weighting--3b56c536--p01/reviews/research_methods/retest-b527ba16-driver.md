# Executable independent V3 check

Run this from the archived project directory. The Markdown file preserves the exact command.

```sh
python3 -B - <<'PY'
import csv,json,itertools,random,subprocess,sys
from collections import Counter
from fractions import Fraction as F
rng=random.Random(3741)
cases=0
for n in [3,4,5,6]:
    labels=list('abcdef'[:n])
    for rep in range(8):
        truth=rng.sample(labels,n)
        ballots=[]
        if rep==0:
            ballots=[('x',labels),('y',labels[::-1])]
        else:
            for g in 'aabcc':
                ballots.append((g,rng.sample(labels,n)))
        profile={'candidates':labels,'truth':truth,'ballots':[{'group':g,'order':o} for g,o in ballots]}
        proc=subprocess.run([sys.executable,'-B','panel.py','analyze','-'],input=json.dumps(profile),capture_output=True,text=True,check=True)
        got=json.loads(proc.stdout)
        for mode in ['group','ballot']:
            groups=Counter(g for g,_ in ballots)
            rankings={o:set(itertools.combinations(o,2)) for o in itertools.permutations(labels)}
            scores={o:sum(len(pairs-set(itertools.combinations(b,2)))*(F(1,groups[g]) if mode=='group' else 1) for g,b in ballots) for o,pairs in rankings.items()}
            opts=[o for o,v in scores.items() if v==min(scores.values())]
            heads={a:sum(o[0]==a for o in opts) for a in labels}
            dist=[len(rankings[o]-set(itertools.combinations(truth,2))) for o in opts]
            r=got[mode]
            assert len(opts)==r['optimal_orders'] and heads==r['optimal_orders_by_first'] and [min(dist),max(dist)]==r['optimal_truth_distance_range']
            if rep==0 and mode=='group':print('fully symmetric',n,len(opts),r['optimal_truth_distance_range'],r['optimal_orders_by_first'])
            cases+=1
print('Exhaustive permutation oracle matches total counts, by-head counts, and both distance extrema on',cases,'fits.')
with open('evidence/trials.csv') as f: rows=list(csv.DictReader(f))
print('Released rows',len(rows),'columns',list(rows[0]))
print('Unique seeds per cell',dict(Counter(r['cell'] for r in rows)))
PY
```
