import csv,json,subprocess,sys,tempfile
from pathlib import Path
def read(p):return list(csv.DictReader(p.open()))
with tempfile.TemporaryDirectory() as t:
    td=Path(t); pivot='2024-05-04';cut='2024-05-03'
    rows=[r for r in read(Path('data/matches.csv')) if r['date']<='2024-05-07']
    oldrows=rows
    changed=[dict(r,home_goals='12',away_goals='0') if r['date']==pivot else r for r in rows]
    online=[]
    for ix,src in enumerate([oldrows,changed]):
        data=td/f'{ix}.csv';out=td/str(ix)
        with data.open('w') as f:
            wr=csv.DictWriter(f,fieldnames=src[0]);wr.writeheader();wr.writerows(src)
        subprocess.run([sys.executable,'-B','scoreline.py','online','--data',str(data),'--cutoff',cut,'--out',str(out)],check=True,stdout=subprocess.DEVNULL)
        online.append(read(out/'predictions.csv'))
    a,b=online
    assert len(a)==len(b)>0
    affected=0
    for u,v in zip(a,b):
        assert (u['date'],u['home'],u['away'])==(v['date'],v['home'],v['away'])
        assert int(u['train_n'])==sum(r['date']<u['date'] for r in oldrows)
        keys=['p_home','p_draw','p_away','model_id','train_sha256']
        assert all(u[k]==v[k] for k in u if k.startswith('fixed_') and not k.endswith(('nll','brier')))
        if u['date']<=pivot:
            assert all(u[k]==v[k] for k in keys)
        else:
            assert u['model_id']!=v['model_id'] and abs(float(u['p_home'])-float(v['p_home']))>1e-7
            affected+=1
    assert affected>0
    print('cutoff',cut,'pivot',pivot,'same-day',sum(r['date']==pivot for r in a),'later affected',affected,'held out',len(a))
    i=next(i for i,r in enumerate(a) if r['date']>pivot)
    print('next',a[i]['date'],a[i]['home'],a[i]['away'],a[i]['p_home'],'->',b[i]['p_home'])
