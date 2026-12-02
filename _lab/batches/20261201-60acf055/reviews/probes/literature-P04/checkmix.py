from csv import DictReader
from pathlib import Path
from fractions import Fraction as F
from sys import argv
base,sens=map(Path,argv[1:])
def table(dir,name): return list(DictReader((dir/(name+'.csv')).open()))
candidates={(r['p'],r['length'],r['family'],r['threshold']):r for r in table(base,'candidates')}
policies={(r['budget'],r['comparison'],r['family']):r for r in table(sens,'policies')}
outs=table(sens,'outcomes'); count=0
for r in outs:
    p=policies[r['budget'],r['comparison'],r['family']]
    if p['status']=='unattainable':
        assert r['conditional']=='' and r['window']=='' and p['realized_null_fa']==''
        count+=1
        continue
    a,b=[candidates[r['p'],r['length'],r['family'],p[k]] for k in ('conservative','sensitive')]
    w=F(p['sensitive_share'])
    def mix(k): return (1-w)*F(a[k])+w*F(b[k])
    for k in ('early','entered','window','late','no_alarm'):assert mix(k)==F(r[k])
    assert mix('null_fa')==F(p['realized_null_fa'])
    if p['comparison']!='deterministic_cap':assert mix('null_fa')==F(p['target'])
    assert F(r['conditional'])==mix('window')/mix('entered')
print('outcomes',len(outs),'including unattainable',count)
for r in table(sens,'comparison'):
    if F(r['budget'])==F('0.05') and F(r['p'])==F('.9') and int(r['length'])==3:
        print(r['comparison'],r['higher'],100*float(F(r['cusum_minus_run'])))
