"""Independent SVD and public CLI-contract recheck. Usage: python probe.py PROJECT OLD_BUNDLE [UCI_ZIP]."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

import numpy as np

project = Path(sys.argv[1]).resolve()
old_bundle = Path(sys.argv[2]).resolve()


def run(*args, status=0):
    result = subprocess.run([sys.executable, '-B', str(project/'mileage.py'), *map(str,args)],
                            capture_output=True, text=True)
    assert result.returncode == status, (args, result.returncode, result.stdout, result.stderr)
    if status:
        assert not result.stdout
    return result.stdout


def export(path):
    return list(csv.DictReader(io.StringIO(run('audit',path,'--rows'))))


def check(work):
    source = project/'data/auto-mpg.data'
    if len(sys.argv)>3:
        archive_path=Path(sys.argv[3])
        assert hashlib.sha256(archive_path.read_bytes()).hexdigest() == '5fc1507522b73b8050d3aa45df51eefe1b666ae5f428a5f1347b6483339f1003'
        with zipfile.ZipFile(archive_path) as z:
            assert z.read('auto-mpg.data') == source.read_bytes()
    lines=source.read_text().splitlines()
    data=np.array([[float(v) if v!='?' else np.nan for v in line.partition('"')[0].split()] for line in lines])
    old=np.flatnonzero(data[:,6]<80)
    order=sorted(old, key=lambda i: hashlib.sha256(f'554/{i+1}'.encode()).digest())
    train,cal,hist=np.split(order,[185,247])
    future=np.flatnonzero(data[:,6]>=80)
    hp=np.nanmedian(data[train,3])
    x=np.column_stack([data[:,1], np.log(data[:,2]), np.log(np.where(np.isnan(data[:,3]), hp, data[:,3])),
                       np.log(data[:,4]),data[:,5],1900+data[:,6],data[:,7]==2,data[:,7]==3,
                       np.isnan(data[:,3])])
    means,std=x[train].mean(axis=0),x[train].std(axis=0)
    z=(x-means)/np.where(std>0,std,1)
    y=data[:,0]
    intercept=y[train].mean()
    beta=np.linalg.lstsq(np.concatenate((z[train],np.sqrt(2)*np.eye(9))),
                         np.concatenate((y[train]-intercept,np.zeros(9))),rcond=None)[0]
    predicted=intercept+z@beta
    radius=np.sort(abs(y[cal]-predicted[cal]))[56]
    assert abs(radius-4.550613248316857)<1e-11
    current=work/'fit.json'
    run('train','--out',current)
    bundle=json.loads(current.read_text())
    fresh=export(current)
    actual_legacy=export(old_bundle)
    assert json.loads(old_bundle.read_text())['format']=='mileage-intervals/v1'
    by_id={int(r['id']):r for r in actual_legacy}
    assert len(by_id)==len(fresh)==151
    fields=('point_mpg','lower_mpg','upper_mpg','covered','partition','observed_mpg')
    served=('served_point_mpg','served_lower_mpg','served_upper_mpg','served_covered')
    for row in fresh:
        i=int(row['id'])-1
        assert abs(predicted[i]-float(row['point_mpg']))<1e-11
        assert (abs(predicted[i]-y[i])<=radius) == (row['covered']=='True')
        assert row['serving_status']=='estimated'
        assert all(row[k]==row[f] for k,f in zip(served,fields[:4]))
        legacy=by_id[int(row['id'])]
        assert all(legacy[f]==row[f] for f in fields)
        assert legacy['serving_status']=='unknown' and all(not legacy[k] for k in served)
    legacy_pred=run('predict',old_bundle,project/'examples/citroen.json')
    assert legacy_pred==run('predict',current,project/'examples/citroen.json')
    print('SVD radius',radius, 'hits/denominators and MAE',
          [(int(np.count_nonzero(abs(y[a]-predicted[a])<=radius)),len(a),float(np.mean(abs(y[a]-predicted[a])))) for a in (hist,future)])
    print('actual v1 and fresh v2: same 151 raw rows and identical Citroen prediction; v1 serving eligibility unknown')
    # Change 22 different held-out cars; include a car exactly at the fit-span
    # limit and some marginal extrapolations that should still get estimates.
    high=data[train,4].max(); low=data[train,4].min(); bound=high+(high-low)
    changed_lines=lines[:]
    edit={}
    for j,i in enumerate(list(hist[:13])+list(future[:9])):
        weight=[40000,bound,bound+1,high+1][j%4]
        left,_,name=lines[i].partition('"')
        values=left.split();values[4]=str(weight)
        changed_lines[i]=' '.join(values)+' "'+name
        edit[int(i+1)]=weight
    modified=work/'mixed.data'
    modified.write_text('\n'.join(changed_lines)+'\n')
    mixed=work/'mixed.json'
    run('train','--out',mixed,'--data',modified)
    other=json.loads(mixed.read_text())
    assert all(other[k]==bundle[k] for k in ('fit_ids','model','calibration'))
    looked=export(mixed)
    assert len(looked)==151
    def on_car(pair):
        row,input_record=pair
        i=int(row['id'])
        f=work/f'{i}.car'
        f.write_text(json.dumps(input_record['features']))
        pred=json.loads(run('predict',mixed,f))
        expect=((i not in edit) or edit[i]<=bound)
        assert (pred['status']=='estimated')==expect
        assert row['serving_status']==pred['status']
        if expect:
            assert list(map(float,(row['served_lower_mpg'],row['served_upper_mpg'])))==pred['interval_mpg']
        else:
            assert pred['interval_mpg'] is None and all(not row[k] for k in served)
        return row['partition'], row['serving_status']
    with ThreadPoolExecutor(5) as pool:
        counts=Counter(pool.map(on_car,zip(looked,other['held_out'])))
    print('151 fresh CLI predictions checked after 22 mixed support edits',counts)
    # Exercise the original two contradictions, then separately a year/partition mismatch.
    for path in (current,old_bundle):
        b=json.loads(path.read_text())
        one=b['held_out'][0]
        one['covered']=not one['covered']
        damaged=work/'flags.json';damaged.write_text(json.dumps(b))
        run('audit',damaged,status=2);run('audit',damaged,'--rows',status=2)
    b=json.loads(current.read_text());b['held_out'][0]['serving_status']='abstained'
    damaged=work/'service.json';damaged.write_text(json.dumps(b))
    run('audit',damaged,status=2);run('audit',damaged,'--rows',status=2)
    print('contradictory covered flag (v1/v2) and serving flag (v2) rejected for summary and CSV')
    for path in (current,old_bundle):
        b=json.loads(path.read_text())
        car=next(row for row in b['held_out'] if row['id']==312)
        car['partition']='historical'
        damaged=work/'partition.json';damaged.write_text(json.dumps(b))
        run('audit',damaged,status=2);run('audit',damaged,'--rows',status=2)
        for variant in ('negative_id','duplicate_id','fit_cal_swapped'):
            b=json.loads(path.read_text())
            if variant=='negative_id':
                b['held_out'][0]['id']=-3
            elif variant=='duplicate_id':
                b['held_out'][0]['id']=b['calibration'][0]['id']
            else:
                b['fit_ids'][0],b['calibration'][0]['id']=b['calibration'][0]['id'],b['fit_ids'][0]
            damaged=work/f'{variant}.json';damaged.write_text(json.dumps(b))
            run('audit',damaged,status=2);run('audit',damaged,'--rows',status=2)
    print('contradictory time cohorts, negative or overlapping IDs and switched fit/calibration IDs refused on both formats')
    shifted=work/'noncontiguous.data'
    shifted.write_text('\n'.join(('\n' if i%5==0 else '')+line for i,line in enumerate(lines))+'\n')
    sparse=work/'noncontiguous.json'
    run('train','--data',shifted,'--seed',558,'--out',sparse)
    assert len(export(sparse))==151
    print('legitimate source containing blank lines, noncontiguous IDs and another seed loads and serves 151 audit rows')


if __name__=='__main__':
    with TemporaryDirectory() as folder:
        check(Path(folder))
