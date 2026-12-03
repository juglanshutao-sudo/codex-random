"""Independent rational oracle and cost-prefix checks at public CLI boundaries."""
import json
import math
import random
import subprocess
import sys
from fractions import Fraction

rng = random.Random(136904)
queries = [{'num':rng.randrange(-1000,1001),'den':rng.randrange(1,501),
            'base':rng.randrange(2,37)} for _ in range(64)]
queries += [{'num':-q['num']*2,'den':-q['den']*2,'base':q['base']} for q in queries[:16]]
queries += [{'num':0,'den':-100000,'base':36},{'num':10**18,'den':100000,'base':2}]
weights=[1,7,19]


def call(script, items, args):
    cmd = [sys.executable,'-B',script,'-',*args]
    return json.loads(subprocess.check_output(cmd,input=json.dumps(items).encode()))


def shape(query):
    frac = abs(Fraction(query['num'],query['den']))
    rem = frac.numerator % frac.denominator
    seen = {}
    while rem and rem not in seen:
        seen[rem] = len(seen)
        rem = (rem*query['base'])%frac.denominator
    return (seen[rem],len(seen)-seen[rem]) if rem else (len(seen),0)


count = 0
for cache in ['shared','none']:
    for model in ['unit','halvings']:
        args = ['--cache',cache,'--model',model]
        result = call('sensitivity.py',queries,[*args,'--weights',*map(str,weights)])
        for name,ordered in [('given',queries),('reversed',queries[::-1])]:
            report = call('orbit.py',ordered,args)
            total=[0]*len(weights)
            for idx,(query,row,p) in enumerate(zip(ordered,report['rows'],result[name]['prefixes'])):
                assert shape(query)==(row['prefix'],row['period'])
                for j,w in enumerate(weights):
                    arms=[sum(number*(w if event=='trial_mod' else 1) for event,number in row['cost'][arm].items())
                          for arm in ['walk','order']]
                    total[j]+=arms[1]-arms[0]
                    assert total[j]==result[name]['weights'][str(w)]['delta'][idx]
                    assert total[j]==p['constant']+w*p['trial_coefficient']
                count+=1
            print(cache,model,name,total)
print('matching rational shapes and three weighted prefix totals for rows',count)
