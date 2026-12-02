import csv,itertools,json,math,subprocess,sys
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from panel import simulate,analyze
base=Path(sys.argv[1]); orders=[''.join(p) for p in itertools.permutations('ABCDE')]
bits={p:sum((p.index(x)>p.index(y))<<i for i,(x,y) in enumerate(itertools.combinations('ABCDE',2))) for p in orders}
acc=defaultdict(list)
for f in ('trials.csv','summary.json','counterexamples.json'):
    assert (base/f).read_bytes()==(Path('evidence')/f).read_bytes()
rows=list(csv.DictReader((base/'trials.csv').open()))
for row in rows:
    sizes,regime=row['cell'].split('_');sizes=list(map(int,sizes.split('-')))
    p=simulate(int(row['seed']),sizes,regime)
    actual=analyze(p)
    for method,res in actual.items():
        gs=Counter(b['group'] for b in p['ballots'])
        votes=[(bits[''.join(b['order'])], (math.lcm(*sizes)//gs[b['group']] if method=='group' else 1)) for b in p['ballots']]
        costs={o:sum((bits[o]^b).bit_count()*w for b,w in votes) for o in orders}
        winners=[o for o,c in costs.items() if c==min(costs.values())]
        hist=Counter(o[0] for o in winners)
        dd=[(bits[o]^bits[row['truth']]).bit_count() for o in winners]
        assert res['optimal_orders']==int(row[f'{method}_optimal_count'])==len(winners)
        assert all(hist[c]==num for c,num in res['optimal_orders_by_first'].items())
        assert res['optimal_truth_distance_range']==[min(dd),max(dd)]==[int(row[f'{method}_{a}_distance']) for a in ('min','max')]
        assert res['witness']==list(min(winners))
        if row['cell']=='13-1-1-1_shared':acc[method].append((min(dd),max(dd)))
print("Matched byte replay; 480 profiles, 960 weighting cases, all candidate-head counts and extremal distances against 120 enumerated orders per case.")
for m,moments in acc.items():print(m,"variable",sum(a!=b for a,b in moments),"mean endpoints",[str(Fraction(sum(i[j] for i in moments),len(moments))) for j in (0,1)])
s=list('IHGFEDCBA')
p={'candidates':s,'truth':s,'ballots':[{'group':str(i),'order':o} for i,o in enumerate((s,s[::-1]))]}
run=lambda:json.loads(subprocess.run([sys.executable,'-B','panel.py','analyze','-'],input=json.dumps(p),text=True,capture_output=True,check=True).stdout)
for v in run().values():
    assert v['optimal_orders']==math.factorial(9) and set(v['optimal_orders_by_first'].values())=={math.factorial(8)} and v['optimal_truth_distance_range']==[0,36]
del p['truth']
assert all('optimal_truth_distance_range' not in v for v in run().values())
print("Nine-name reverse-pair CLI yielded 362880 optima, 40320 per head, distance range 0..36. Omitting truth preserved counts and removed the truth range.")
