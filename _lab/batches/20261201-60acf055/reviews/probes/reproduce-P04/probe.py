import csv, json, pathlib, subprocess, sys
from fractions import Fraction as F
from itertools import product
from math import prod
source=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
base=json.loads((source/'examples/shift.json').read_text())
def study(name,data):
    (out/(name+'.json')).write_text(json.dumps(data))
    dest=out/name
    subprocess.run([sys.executable,'-B',str(source/'alarm.py'),'study',str(out/(name+'.json')),'--out',str(dest),'--fractions'],check=True,stdout=subprocess.DEVNULL)
    return dest
def rows(dest,key):
    with (dest/(key+'.csv')).open() as f:return list(csv.DictReader(f))
for name,budget in [('fourpct','0.04'),('copied','0.04761719020773097'),('exact','476171902077309740495999258135681230801/10000000000000000000000000000000000000000')]:
    dest=study(name,{**base,'budget':budget})
    print(name,'thresholds',[r['threshold'] for r in rows(dest,'calibration')],[(r['p'],r['length'],float(F(r['cusum'])),float(F(r['run']))) for r in rows(dest,'grid') if (r['p'],r['length']) in [('2/5','12'),('9/10','3')]])
tiny={**base,'horizon':7,'start':3,'p0':'1/4','probabilities':['2/3'],'lengths':[2],
      'focus':{'p':'2/3','length':2},'up':3,'down':2,'budget':'1/3','cusum_thresholds':[2,4,7],'run_thresholds':[1,2,3]}
dest=study('tiny',tiny);ps=[F(1,4)]*2+[F(2,3)]*2+[F(1,4)]*3
for r in rows(dest,'candidates'):
    amounts=[F(0)]*4
    for bits in product([0,1],repeat=7):
        t=8
        if r['threshold']!='off':
            h=int(r['threshold'])
            for j in range(1,8):
                run=all(bits[j-h:j]) if j>=h else False
                cross=any(sum(3 if b else -2 for b in bits[k:j])>=h for k in range(j))
                if (run if r['family']=='run' else cross):t=j;break
        ix=0 if t<3 else 1 if t<=4 else 2 if t<=7 else 3
        amounts[ix]+=prod(p if b else 1-p for b,p in zip(bits,ps))
    assert amounts==[F(r[k]) for k in ('early','window','late','no_alarm')]
    assert F(r['conditional'])==amounts[1]/(1-amounts[0])
print('all 8 candidate outcome partitions and conditional probabilities match enumeration of all 128 weighted length-7 paths')
