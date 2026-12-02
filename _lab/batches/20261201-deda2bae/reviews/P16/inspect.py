"""Stand-alone review. Run in frozen source directory with OPENBLAS_NUM_THREADS=1."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

def cli(*args):
    return subprocess.run([sys.executable,'-B','scoreline.py',*map(str,args)],text=True,capture_output=True)

def ok(*args):
    p=cli(*args)
    assert p.returncode==0,(args,p.stdout,p.stderr)

def read(path):
    return json.loads(path.read_text())

def writecsv(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)

def pmfs(mu):
    result=[math.exp(-mu)]
    for k in range(1,300):
        result.append(result[-1]*mu/k)
    return result

def resultprobs(h,a):
    hp,ap=pmfs(h),pmfs(a)
    return [math.fsum(p*math.fsum(ap[:i]) for i,p in enumerate(hp)),
            math.fsum(p*q for p,q in zip(hp,ap)),
            math.fsum(q*math.fsum(hp[:j]) for j,q in enumerate(ap))]

data=Path('data/matches.csv')
with tempfile.TemporaryDirectory() as scratch:
    tmp=Path(scratch)
    ok('run','--data',data,'--cutoff','2023-08-01','--out',tmp/'real')
    report=read(tmp/'real/report.json')
    pred=list(csv.DictReader((tmp/'real/predictions.csv').open()))
    totals={k:[0.,0.,0.] for k in ('','base_')}
    bins=[[0,0.,0] for _ in range(5)]
    for row in pred:
        hg,ag=int(row['home_goals']),int(row['away_goals'])
        cat=0 if hg>ag else 1 if hg==ag else 2
        for prefix,acc in totals.items():
            h,a=[float(row[prefix+s]) for s in ['mu_home','mu_away']]
            prob=resultprobs(h,a)
            assert all(abs(float(row[prefix+'p_'+s])-p)<2e-14 for s,p in zip(['home','draw','away'],prob))
            increments=[sum(mu-g*math.log(mu)+math.lgamma(g+1) for mu,g in [(h,hg),(a,ag)]),-math.log(prob[cat]),sum((v-int(i==cat))**2 for i,v in enumerate(prob))]
            for i,z in enumerate(increments):
                acc[i]+=z
            if not prefix:
                b=bins[min(int(prob[0]*5),4)];b[0]+=1;b[1]+=prob[0];b[2]+=cat==0
    for prefix,tot in totals.items():
        means=[v/len(pred) for v in tot]
        expected=report['baseline' if prefix else 'team']
        assert all(abs(expected[k]-v)<1e-13 for k,v in zip(['score_nll','result_nll','brier'],means))
        print('380 match independent NLL/resultNLL/Brier',prefix or 'team',means)
    print('home-win reliability 5 uniform bins (N,mean_p,observed):',[(n,round(s/n,4),round(y/n,4)) for n,s,y in bins if n])
    rows=list(csv.DictReader(data.open()));cutoff='2023-08-12'
    changed=[({**r,'home_goals':'0','away_goals':'0'} if r['date']>=cutoff else r) for r in rows]
    writecsv(tmp/'changed.csv',changed)
    for path,label in [(data,'ordinary'),(tmp/'changed.csv','altered')]:
        ok('train','--data',path,'--cutoff',cutoff,'--out',tmp/(label+'.json'))
    assert read(tmp/'ordinary.json')==read(tmp/'altered.json')
    print('cutoff-day fixtures',sum(r['date']==cutoff for r in rows),'training N',read(tmp/'ordinary.json')['train_n'],'all cutoff and future scores replaced, model identical')
    for h,a in [(0,99),(99,0)]:
        cases=[dict(date=f'2020-01-{i:02}',season='20',home='H',away='A',home_goals=h,away_goals=a) for i in range(1,26)]
        cases.append({**cases[-1],'date':'2020-01-26','home_goals':int(h<a),'away_goals':int(h>a)})
        path=tmp/f'{h}.csv';writecsv(path,cases)
        model,ticket,receipt=[tmp/(f'{h}'+s+'.json') for s in ['model','ticket','receipt']]
        ok('train','--data',path,'--cutoff','2020-01-26','--out',model)
        ok('predict','--model',model,'--date','2020-01-26','--home','H','--away','A','--out',ticket)
        ticket_data=read(ticket)
        side=0 if h<a else 2
        exact=resultprobs(*ticket_data['rates'])[side]
        predprob=ticket_data['home_draw_away'][side]
        record=cli('record','--input',ticket,'--home-goals',cases[-1]['home_goals'],'--away-goals',cases[-1]['away_goals'],'--out',receipt)
        backtest=cli('run','--data',path,'--cutoff','2020-01-26','--out',tmp/f'{h}run')
        print('tail train goals',h,a,'rates',ticket_data['rates'],'published rare p',predprob,'independent p',exact,'expected result NLL',-math.log(exact),'record/run',record.returncode,backtest.returncode,record.stderr.strip(),backtest.stderr.strip())
