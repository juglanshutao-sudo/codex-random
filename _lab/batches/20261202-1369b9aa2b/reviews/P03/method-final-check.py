"""Replay three arms from the public instance generator and independent evaluators."""
import csv
import gzip
import itertools
import random
from functools import lru_cache
from statistics import mean
from experiment import instance


def oracle(spec, scale):
    jobs = {record['id']: record for record in spec['jobs']}

    @lru_cache(maxsize=None)
    def score(order):
        first, second = [], []
        for i, name in enumerate(order):
            job = jobs[name]
            origin = jobs[order[i-1]]['family'] if i else ''
            for m, parts in [('m1',first), ('m2',second)]:
                change = spec['setup'][m][origin][job['family']] if i else 0
                parts.append(job[m] + scale*change)
        return max(sum(first[:i+1]) + sum(second[i:]) for i in range(len(order)))

    priority = sorted(jobs, key=lambda j: (-(jobs[j]['m1']+jobs[j]['m2']), j))
    ins = ()
    for job in priority:
        options = [ins[:i] + (job,) + ins[i:] for i in range(len(ins)+1)]
        ins = min(options, key=lambda o: (score(o),o))
    left = sorted((j for j in jobs if jobs[j]['m1']<=jobs[j]['m2']),key=lambda j:(jobs[j]['m1'],j))
    right = sorted(set(jobs)-set(left),key=lambda j:(-jobs[j]['m2'],j))
    johnson = tuple(left+right)
    families = list(dict.fromkeys(jobs[j]['family'] for j in johnson))
    family = tuple(j for f in families for j in johnson if jobs[j]['family']==f)
    return score, (johnson,family,ins), min(map(score,itertools.permutations(jobs)))


def search(score, order, seed, n_moves):
    rng = random.Random(seed)
    directions = [(i,j) for i in range(len(order)) for j in range(len(order)) if j!=i and j!=i-1]
    value = score(order)
    for t in range(n_moves):
        if not t%len(directions):
            rng.shuffle(directions)
        i,j = directions[t%len(directions)]
        candidate = list(order)
        candidate.insert(j,candidate.pop(i))
        if score(tuple(candidate)) < value:
            order,value = tuple(candidate),score(tuple(candidate))
    return value


last=None
counts=0
gaps=[]
with gzip.open('evidence/v3/charged.csv.gz','rt') as source:
    for record in csv.DictReader(source):
        r = {k:int(v) for k,v in record.items()}
        key = r['shop_seed'],r['scale']
        if key!=last:
            score,starts,opt = oracle(instance(key[0]),key[1])
            last=key
        assert r['opt']==opt and r['insertion_start']==score(starts[2])
        for order,arm,used in zip(starts,['johnson','family','insertion'],[1,1,21]):
            budget=r['budget']
            assert search(score,order,r['move_seed'],budget-used)==r[arm+'_end_makespan']
            assert r[arm+'_calls']==budget
            full = budget if used==1 else 6+budget-used
            visited=6*budget if used==1 else sum(i*i for i in range(1,7))+6*(budget-used)
            assert (full,visited)==(r[arm+'_full_length_calls'],r[arm+'_job_visits'])
        if r['scale']==8 and r['budget']==24:
            gaps.append(tuple(100*(r[arm+'_end_makespan']/opt-1) for arm in ['johnson','family','insertion']))
        counts+=1
print('three independently scored endpoints, exact objective and accounting for rows',counts)
print('scale 8 budget 24, mean gaps in %', [round(mean(x),8) for x in zip(*gaps)])
