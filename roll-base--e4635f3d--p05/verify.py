"""Run failure, recovery, exception and replay tests through the public CLI."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import numpy as np
import tifffile

ROOT=Path(__file__).resolve().parent

def cli(*args,ok=True):
    run=subprocess.run([sys.executable,str(ROOT/'rollbase.py'),*map(str,args)],capture_output=True,text=True)
    assert (run.returncode==0)==ok,(args,run.stdout,run.stderr)
    return (run.stdout if ok else run.stderr).strip()

def read(p): return json.loads(p.read_text())

def same(a,b):
    a,b=map(tifffile.imread,(a,b)); assert a.dtype==b.dtype==np.uint16 and np.array_equal(a,b)
    return hashlib.sha256(a.tobytes()).hexdigest()

def verify(work):
    recipe=work/'r.json'; inputs=work/'roll'; shutil.copytree(ROOT/'examples/control',inputs)
    cli('init',inputs,recipe,'--linear'); cli('set',recipe,'01','--base-a',15,2,33,10,'--neutral',76,52,20,16)
    cli('set',recipe,'02','--base-b',15,2,33,10)
    bad=cli('lock',recipe,ok=False); assert 'disagree in G' in bad and '15, 2, 33, 10' in bad
    assert read(recipe)['lock'] is None
    badrect=cli('set',recipe,'03','--crop',20,20,300,12,ok=False); assert 'outside' in badrect
    cli('set',recipe,'01','--base-b',144,2,30,10)
    for fid in ['01','02','03']: cli('set',recipe,fid,'--check',15,2,33,10,'--crop',1,17,198,101)
    cli('lock',recipe); cli('export',recipe,work/'first'); first=work/'first'
    detail=read(first/'report.json')['frames']; assert [f['status'] for f in detail]==['OK','CHECK','RESCAN']
    assert detail[1]['issues']==['border mismatch G']; assert detail[2]['counts']['sensor_light']==[1221,0,0]
    mask=tifffile.imread(first/'flags-03.tif'); assert np.all(mask[15:48,125:162,0]&2) and not np.any(mask[:,:,1:]&2)
    cli('export',first/'recipe.json',work/'reopened'); digests=[same(first/f'positive-{f}.tif',work/'reopened'/f'positive-{f}.tif') for f in ['01','02','03']]
    cli('set',recipe,'03','--bypass','on'); cli('set',recipe,'02','--gain',1.4,1,.85); assert 'draft' in cli('export',recipe,work/'blocked',ok=False).lower()
    cli('lock',recipe); cli('export',recipe,work/'exceptions'); newer=work/'exceptions'
    assert not (newer/'positive-03.tif').exists() and read(newer/'report.json')['frames'][2]['status']=='BYPASS'
    same(first/'positive-01.tif',newer/'positive-01.tif'); assert not np.array_equal(*[tifffile.imread(p/'positive-02.tif') for p in (newer,first)])
    with (inputs/'C02.tif').open('ab') as f: f.write(b'changed')
    assert 'source changed' in cli('export',recipe,work/'failed',ok=False); assert not (work/'failed').exists()
    cli('export',ROOT/'evidence/field/recipe.json',work/'real'); real=same(ROOT/'evidence/field/positive-01.tif',work/'real/positive-01.tif')
    return {'bad_lock':bad,'corrected_decisions':[e['status'] for e in detail], 'C03_sensor_light_pixels_RGB':detail[2]['counts']['sensor_light'],'reopened_pixel_sha256':digests,'field_pixel_sha256':real,'exception_and_source_change_tests':'passed'}

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp: print(json.dumps(verify(Path(tmp)),indent=2))
