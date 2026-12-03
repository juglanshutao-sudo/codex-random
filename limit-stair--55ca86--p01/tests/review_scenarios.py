"""Replay independent V1 review designs, side by side with the rank-completion interval."""
import argparse
import csv
import gzip
import io
from collections import defaultdict
from pathlib import Path
from statistics import mean
import sys

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from rkm import staircase, estimate


def run(out):
    out.mkdir(exist_ok=True,parents=True)
    fields=['scenario','rep','seed','reported_detections','true_q','point','risk_at_point',
            'v1_lo','v1_hi','v1_cover','v1_zero_width','rank_lo','rank_hi',
            'rank_hi_closed','rank_cover','rank_two_sided','rank_width']
    sums=defaultdict(list)
    with (out/'regression_rows.csv.gz').open('wb') as binary, gzip.GzipFile(
         filename='',mode='wb',mtime=0,fileobj=binary) as gz, io.TextIOWrapper(gz,newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        for scenario,reps,seed in [('single_low_uniform',2000,6711),('single_low_atom',2000,6711),
                                   ('rare_low_random',10000,71204)]:
            rng=np.random.default_rng(seed)
            for rep in range(reps):
                if scenario=='rare_low_random':
                    x=rng.random(100)
                    limits=np.where(rng.random(100)<.01,0.,2.)
                    p,q=.1,.1
                elif scenario=='single_low_uniform':
                    x=rng.uniform(2,5,100)
                    limits=np.r_[1.,np.full(99,10.)]
                    p,q=.1,2.3
                else:
                    x=np.where(rng.random(100)<.89,.5,5.)
                    limits=np.r_[1.,np.full(99,10.)]
                    p,q=.9,5.
                seen=x>=limits
                result=estimate(staircase(np.maximum(x,limits),seen),p)
                v1lo,v1hi=result['greenwood_diagnostic']['interval']
                rank=result['population_interval']
                lo,hi=rank['ci95']
                assert hi is not None and v1hi is not None
                info=result['effective_information']['at_point']
                row=dict(zip(fields,[scenario,rep,seed,int(sum(seen)),q,result['point'],
                                     info['risk'] if info else None,v1lo,v1hi,int(v1lo<=q<=v1hi),
                                     int(v1lo==v1hi),lo,hi,int(rank['upper_closed']),
                                     int(lo<=q and (q<=hi if rank['upper_closed'] else q<hi)),
                                     int(rank['ci_type']=='two_sided'),hi-lo]))
                writer.writerow(row)
                sums[(scenario,'all')].append(row)
                if scenario=='rare_low_random':
                    sums[(scenario,str(min(5,int(sum(seen)))))].append(row)
    with (out/'regression_summary.csv').open('w',newline='') as file:
        cols=['scenario','detections_bin','reps','v1_covered','v1_zero_width',
              'rank_covered','rank_two_sided','rank_mean_width']
        writer=csv.writer(file)
        writer.writerow(cols)
        for (scenario,group),data in sums.items():
            writer.writerow([scenario,group,len(data),sum(i['v1_cover'] for i in data),
                             sum(i['v1_zero_width'] for i in data),sum(i['rank_cover'] for i in data),
                             sum(i['rank_two_sided'] for i in data),mean(i['rank_width'] for i in data)])
    fixed=sums['single_low_uniform','all']
    random=sums['rare_low_random','all']
    assert sum(r['v1_cover'] for r in fixed)==0
    assert sum(r['v1_cover'] for r in random)==4209
    assert sum(r['v1_cover'] for r in sums['rare_low_random','1'])==0
    assert all(r['rank_cover'] for rows in sums.values() for r in rows)
    print((out/'regression_summary.csv').read_text(),end='')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    run(parser.parse_args().out)
