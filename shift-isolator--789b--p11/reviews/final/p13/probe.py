"""Portable replay of the /root/p13 final-review probe. Run from the project root."""
import os
if not __debug__:
    raise SystemExit("Run Python with assertions enabled.")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
from pathlib import Path
import csv,subprocess,sys,json,os,sqlite3,tempfile,hashlib,math
from collections import defaultdict
root=Path.cwd()
def call(*args,expect=True):
    r=subprocess.run([sys.executable,'shift.py',*map(str,args)],capture_output=True,text=True)
    assert (r.returncode==0)==expect,(args,r.stdout,r.stderr)
    return r.stdout if expect else r.stderr
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as td:
    d=Path(td);src=d/'src.csv';model=d/'m.json';q=d/'q.json';db=d/'db';handoff=d/'out.csv'
    readings=[1,2,2.5,3,4,5,2,4,6,50,3]
    with src.open('w') as f:
        wr=csv.writer(f);wr.writerow(['cycle','label','iso_score'])
        for i,s in enumerate(readings,1): wr.writerow([i,int(i==10),s])
    call('fit',src,model,'--features','iso_score','--train-end',6,'--cal-end',9,'--sample',4,'--trees',3)
    call('score',model,src,q,'--select-future')
    call('review',q,db,10,'confirmed','bias confirmed')
    expected=sha(db)
    for a in [db,d/'sym',d/'hard']:
        if a.name=='sym': a.symlink_to(db)
        if a.name=='hard': os.link(db,a)
        err=call('export',q,a,'--database',db,expect=False)
        assert 'overlaps input' in err and sha(db)==expected
    for a in [db.with_name('db-wal'),db.with_name('db-journal'),db.with_name('db-shm')]:
        assert 'overlaps input' in call('export',q,a,'--database',db,expect=False)
    assert sqlite3.connect(db).execute('select state,note from decisions').fetchone()==('confirmed','bias confirmed')
    call('export',q,handoff,'--database',db)
    with handoff.open() as f:
        reader=csv.DictReader(f);assert len(reader.fieldnames)==len(set(reader.fieldnames))
        x=next(r for r in reader if r['cycle']=='10')
        print('fields',x['iso_score'], x['sensor.iso_score'], x['review_note'])
        assert float(x['iso_score'])==next(r['iso_score'] for r in json.loads(q.read_text())['queue']['cases'] if r['cycle']==10)
        assert float(x['sensor.iso_score'])==50
    model=root/'evidence/v1/model.json'; q=root/'evidence/v1/queue.json'; src=root/'data/cycles.csv'
    m=json.loads(model.read_text())['model'];cases=json.loads(q.read_text())['queue']['cases']
    with src.open() as f:
        rdr=csv.DictReader(f);fields=rdr.fieldnames; data={int(r['cycle']):r for r in rdr}
    cal=[r for i,r in data.items() if i>m['train_end'] and i<=m['cal_end'] and r['label']=='0']
    for group,pick in [('cooler',1783),('cooler',1428),('valve',1783),('accumulator',1428)]:
        out=d/'regime.json';call('regimes',model,src,q,out,'--group',group,'--cycle',pick)
        art=json.loads(out.read_text()); ref=data[pick]; value=ref[group]
        pool=[r for r in cal if r[group]==value] or cal
        def dist(row):
            terms=[((float(ref[f])-float(row[f]))/scale)**2 for f,(_,scale) in zip(m['features'],m['mad']) if scale]
            return math.sqrt(sum(terms)/len(terms))
        best=min(pool,key=lambda r:(dist(r),int(r['cycle'])))
        assert art['anchor']['cycle']==int(best['cycle'])
        assert abs(art['anchor']['rms_standardized_distance']-dist(best))<1e-12
        group_rows=[r for r in cases if data[r['cycle']][group]==value]
        fpos=sum(int(r['iso_alert'] and data[r['cycle']]['label']=='0') for r in group_rows)
        assert art['conditions'][value]['holdout']['iso_false_alarms']==fpos
        print(group,pick,best['cycle'],len(group_rows),fpos,dist(best))
    partial=d/'one.csv'; sq=d/'single.json'
    with partial.open('w') as file:
        w=csv.DictWriter(file,fieldnames=fields);w.writeheader();w.writerow(data[1783])
    call('score',model,partial,sq)
    call('regimes',model,src,sq,d/'subset.json','--cycle',1783)
    print('partial queue of 1 vs 552 source future cycles',json.loads((d/'subset.json').read_text())['conditions'])

    # Supplement from the final review on cc6b0051.
    complete_queue=d/'complete.json'
    call('score',model,src,complete_queue,'--select-future')
    complete_report=d/'complete-regime.json'
    call('regimes',model,src,complete_queue,complete_report,'--cycle',1783)
    expected_ids={i for i in data if i>m['cal_end']}
    assert len(expected_ids)==552
    for queue_path,report_path in ((sq,d/'subset.json'),(complete_queue,complete_report)):
        report=json.loads(report_path.read_text())
        queue=json.loads(queue_path.read_text())['queue']['cases']
        seen={case['cycle'] for case in queue}
        coverage=report['coverage']
        assert len(queue)==len(seen)
        assert coverage['source_future_cycles']==len(expected_ids)
        assert coverage['queue_cycles']==len(seen)
        assert coverage['complete'] is (seen==expected_ids)
        print('coverage',len(expected_ids),len(seen),coverage['complete'])
