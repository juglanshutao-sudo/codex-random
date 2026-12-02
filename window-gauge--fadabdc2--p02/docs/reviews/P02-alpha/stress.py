import csv, io, json, random, statistics, subprocess, sys, tempfile
from pathlib import Path
path=Path(sys.argv[1]).resolve()
ref=json.loads((path/'evidence/study/summary.json').read_text())
rows=list(csv.DictReader(open(path/'evidence/study/metrics.csv')))
def mean(seed,m):
 a=[]
 for work in ['sawtooth','switch37']:
  raw=[r for r in rows if int(r['seed'])==seed and r['method']==m and r['workload']==work and r['budget']=='8']
  a.append(sum(float(r['error_sum']) for r in raw)/sum(int(r['n']) for r in raw))
 return statistics.mean(a)
xs=[(mean(s,'stratified'),mean(s,'pooled')) for s in range(24)]
rng=random.Random(ref['primary']['bootstrap_seed'])
def ratio(seq): return sum(x for x,y in seq)/sum(y for x,y in seq)
draws=sorted(ratio(rng.choices(xs,k=len(xs))) for _ in range(4000))
def quant(p):
 k=(len(draws)-1)*p; i=int(k); return draws[i]+(draws[i+1]-draws[i])*(k-i)
print('registered reanalysis',ratio(xs),quant(.025),quant(.975),'24 pair fractions below 1:',sum(a<b for a,b in xs))
tempdir=tempfile.TemporaryDirectory(); alias=Path(tempdir.name)/'resonance.csv'; alias.write_text('value\n'+''.join(str(i%16)+'\n' for i in range(8192)))
errors={m:[] for m in ['pooled','periodic','stratified']}
for seed in range(12):
 args=[sys.executable,'-B',str(path/'run.py'),'replay',str(alias),'--seed',str(seed),'--widths','193,511,1024,2048,353,769','--every','31','--budget','8','--pane','128']
 result=subprocess.run(args,check=True,capture_output=True,text=True)
 for r in csv.DictReader(io.StringIO(result.stdout)): errors[r['method']].append(float(r['rank_error']))
print('period=16 deterministic ramp, 12 seed mean errors',[(k,round(statistics.mean(v),8)) for k,v in errors.items()])
