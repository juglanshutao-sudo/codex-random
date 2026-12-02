"""Audit paired finite-seed effects and prefix invariance on two unseen futures."""
import csv
from pathlib import Path
from statistics import mean
import sys
sys.path.insert(0,str(Path.cwd()))
from replay import generate,replay

data=list(csv.DictReader(open('results/bloom.csv')))
for bits in (0,4,10):
    rows=[r for r in data if r['family']=='drift' and int(r['bits_per_key'])==bits]
    effects=[]
    for seed in sorted({r['seed'] for r in rows}):
        paired={r['policy']:r for r in rows if r['seed']==seed}
        assert len(paired)==4 and len({r['trace_sha256'] for r in paired.values()})==1
        effects.append(int(paired['heat']['miss_p95'])-int(paired['overlap']['miss_p95']))
    ranges=[mean(effects[:i]+effects[i+1:]) for i in range(len(effects))]
    print('bits',bits,'differences',effects,'omit-one mean bounds',min(ranges),max(ranges))

prefix=list(generate('drift',47031,3927))
suffixes=[list(generate('uniform',87011,800)),list(generate('monotone',914303,800))]
for budget in (0,4,10):
    prefixes=[]
    for suffix in suffixes:
        logs=[]
        replay(prefix+suffix,'heat',rows=8,grant=4096,log=logs.append,bloom_bits=budget)
        prefixes.append([r for r in logs if r['event']<=len(prefix)])
    assert prefixes[0]==prefixes[1]
    print('two futures, bits',budget,'matched prefix records',len(prefixes[0]),'prefix picks',sum(r['kind']=='pick' for r in prefixes[0]))
