"""Public-CLI regression and independent scalar checks for V2 and V3."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify import DATA, EV, contents, run


def h(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(d):
    model, queue = EV/'model.json', EV/'queue.json'
    db = d/'review.db'
    run('review',queue,db,1783,'confirmed','keep this decision')
    protected = [
        (DATA, ['fit',DATA,'OUT','--train-end',1100,'--cal-end',1400]),
        (model,['score',model,DATA,'OUT','--select-future']),
        (DATA,['score',model,DATA,'OUT','--select-future']),
        (model,['compare',model,queue,1783,1428,'OUT']),
        (queue,['compare',model,queue,1783,1428,'OUT']),
        (queue,['review',queue,'OUT',1783,'expected','keep']),
        (queue,['export',queue,'OUT']),
        (db,['export',queue,'OUT','--database',db]),
        (queue,['evaluate',queue,'OUT']),
        (model,['regimes',model,DATA,queue,'OUT','--cycle',1783]),
        (DATA,['regimes',model,DATA,queue,'OUT','--cycle',1783]),
        (queue,['regimes',model,DATA,queue,'OUT','--cycle',1783])]
    # Use private inputs so any regression cannot modify a packaged artifact.
    copies = {}
    for path, _ in protected:
        if path not in copies:
            clone = d / ('private-'+path.name)
            clone.write_bytes(path.read_bytes())
            copies[path] = clone
    checks = 0
    for source, args in protected:
        src = copies[source]
        for kind in ('same','symlink','hardlink'):
            alias = src if kind == 'same' else d/'alias'
            if kind == 'symlink':
                alias.symlink_to(src.resolve())
            if kind == 'hardlink':
                os.link(src,alias)
            before = h(src)
            result = run(*(alias if arg=='OUT' else copies.get(arg,arg) for arg in args),ok=False)
            assert 'overlaps input' in result.stderr and h(src)==before, (kind, args)
            if kind!='same':
                alias.unlink()
            checks += 1
    for suffix in ('-wal','-shm','-journal'):
        out = Path(str(db)+suffix)
        result = run('export',queue,out,'--database',db,ok=False)
        assert 'overlaps input' in result.stderr and not out.exists()
    with sqlite3.connect(copies[db]) as conn:
        assert conn.execute('select note from decisions').fetchall()==[('keep this decision',)]
    # The original-archive preprocessor rejects an alias before checking bytes.
    archived = d/'archive'
    archived.write_bytes(b'test fixture')
    link = d/'source-link'
    os.link(archived,link)
    z = subprocess.run([sys.executable,'prepare.py',archived,link],capture_output=True,text=True)
    assert z.returncode and 'overlaps input' in z.stderr and archived.read_bytes()==b'test fixture'
    # Reproduce reviewer's sensor name, including a sensor that already uses the prefix.
    inputfile=d/'custom.csv'
    with inputfile.open('w', newline='') as file:
        wr=csv.writer(file)
        wr.writerow(['cycle','label','iso_score','sensor.iso_score'])
        for i,v in enumerate([1,2,2.5,3,4,5,2,4,6,50,3],1):
            wr.writerow([i,int(i==10),v,v/2])
    custom_model,custom_queue=d/'custom.model',d/'custom.queue'
    run('fit',inputfile,custom_model,'--train-end',6,'--cal-end',9,'--trees',3,'--sample',4,
        '--features','iso_score,sensor.iso_score')
    run('score',custom_model,inputfile,custom_queue,'--select-future')
    run('export',custom_queue,d/'columns.csv')
    with (d/'columns.csv').open() as file:
        reader=csv.DictReader(file)
        assert len(reader.fieldnames)==len(set(reader.fieldnames))
        row=next(r for r in reader if r['cycle']=='10')
    expected=next(c for c in contents(custom_queue)['queue']['cases'] if c['cycle']==10)
    assert float(row['iso_score'])==expected['iso_score']
    assert float(row['sensor.iso_score'])==50 and float(row['sensor.sensor.iso_score'])==25
    # Independently select nearest labelled reference with direct arithmetic from source CSV.
    with DATA.open() as file:
        source={int(r['cycle']):r for r in csv.DictReader(file)}
    m=contents(model)['model']
    anchors=[]
    for cycle,near in ((1783,1320),(1428,1299)):
        out=d/f'cooler-{cycle}.json'
        run('regimes',model,DATA,queue,out,'--cycle',cycle)
        assert out.read_bytes()==(Path('evidence/v3')/out.name).read_bytes()
        actual=contents(out)
        cal=[r for i,r in source.items() if 1100<i<=1400 and r['label']=='0']
        matches=[r for r in cal if r['cooler']==source[cycle]['cooler']]
        def squared(r):
            return sum(((float(source[cycle][f])-float(r[f]))/scale[1])**2
                       for f,scale in zip(m['features'],m['mad']) if scale[1])
        ref=min(matches or cal,key=lambda r:(squared(r),int(r['cycle'])))
        anchor=actual['anchor']
        assert int(ref['cycle'])==near==anchor['cycle'] and bool(matches)==anchor['same_condition']
        assert abs(math.sqrt(squared(ref)/7)-anchor['rms_standardized_distance'])<1e-12
        assert anchor['shorter']+anchor['equal']+anchor['longer']==len(m['trees'])
        anchors.append(near)
    # A mismatched historical reading must be refused rather than silently changing the comparison pool.
    altered=d/'altered.csv'
    lines=DATA.read_text().splitlines()
    index=next(i for i,l in enumerate(lines) if l.startswith('1320,'))
    cells=lines[index].split(',')
    cells[-1]='99'
    lines[index]=','.join(cells)
    altered.write_text('\n'.join(lines)+'\n')
    assert 'does not reproduce' in run('regimes',model,altered,queue,d/'unused','--cycle',1783,ok=False).stderr
    return {'direct_symlink_hardlink_checks':checks,'sqlite_sidecars_protected':3,
            'sqlite_decision_reopened':True,'archive_input_protected':True,
            'roundtrip_sensor_values':[50,25],'roundtrip_forest_score':float(row['iso_score']),
            'calibration_anchor_cycles':anchors,'changed_reference_rejected':True}


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        print(json.dumps(verify(Path(tmp)),indent=2))
