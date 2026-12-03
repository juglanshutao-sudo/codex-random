"""Run failure, recovery, exception and replay tests through the public CLI."""
from pathlib import Path
import csv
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

def black_regression(work):
    inputs=work/'black-input'; inputs.mkdir()
    raw=np.full((32,32,3),40000,dtype='uint16'); raw[8:16]=20000; raw[16:]=40800
    tifffile.imwrite(inputs/'broad.tif',raw,photometric='rgb',metadata=None)
    raw[16:]=20000; raw[16,0]=40800
    tifffile.imwrite(inputs/'fleck.tif',raw,photometric='rgb',metadata=None)
    raw[16:]=40000
    tifffile.imwrite(inputs/'zero-density.tif',raw,photometric='rgb',metadata=None)
    recipe=work/'b.json'; out=work/'black-proof'
    cli('init',inputs,recipe,'--linear')
    cli('set',recipe,'01','--base-a',0,0,8,8,'--base-b',12,0,8,8,'--neutral',0,8,8,8)
    for fid in ['01','02','03']: cli('set',recipe,fid,'--crop',0,16,32,16)
    cli('lock',recipe); cli('export',recipe,out)
    entries=read(out/'report.json')['frames']; assert [e['status'] for e in entries]==['CHECK','OK','CHECK']
    assert [e['counts']['output_black'] for e in entries]==[[512]*3,[1]*3,[512]*3]
    for e in [entries[0],entries[2]]:
        assert e['issues']==['output_black RGB'] and 'base' in e['guidance']
        assert e['counts']['sensor_dark']==e['counts']['sensor_light']==[0,0,0]
    with (out/'rescan.csv').open(newline='') as handle: decisions=list(csv.DictReader(handle))
    assert [v['frame'] for v in decisions]==['01','03']
    assert all(v['reason']=='output_black RGB' and 'base' in v['guidance'] for v in decisions)
    assert not tifffile.imread(out/'positive-01.tif').any()
    return {'crop_pixels':512,'broad_above_base':entries[0]['status'],'one_black_pixel':entries[1]['status'],'all_exact_zero_OD':entries[2]['status'],'recovery_guidance':entries[0]['guidance']}


def trial_replay(work):
    source=ROOT/'examples/field.json'; before=source.read_bytes(); trial=work/'trial'; first=work/'adjusted'
    cli('trial',source,'01',trial); assert source.read_bytes()==before
    analysis=read(trial/'comparison.json'); cli('export',trial/'recipe.json',first)
    counts=analysis['after']['counts']; assert counts==read(first/'report.json')['frames'][0]['counts']
    assert counts['output_white']==[0,0,164] and analysis['before']['counts']['output_white']==[1157,1824,2801]
    cli('export',first/'recipe.json',work/'again'); pixelhash=same(first/'positive-01.tif',work/'again/positive-01.tif')
    with tifffile.TiffFile(first/'positive-01.tif') as tif: assert tif.pages[0].tags.get(34675) is None
    compare=work/'multi-trial'; final=work/'multi-final'; previous=work/'first'
    cli('trial',previous/'recipe.json','02',compare,'--span',1.8); cli('export',compare/'recipe.json',final)
    for fid in ['01','03']: same(previous/f'positive-{fid}.tif',final/f'positive-{fid}.tif')
    assert not np.array_equal(tifffile.imread(previous/'positive-02.tif'),tifffile.imread(final/'positive-02.tif'))
    cli('set',compare/'recipe.json','02','--shared-span'); cli('lock',compare/'recipe.json'); cli('export',compare/'recipe.json',work/'restored')
    same(previous/'positive-02.tif',work/'restored/positive-02.tif')
    return {'white_before':analysis['before']['counts']['output_white'],'white_after':counts['output_white'],'span_OD':analysis['after']['span_OD'],'reopened_pixel_sha256':pixelhash,'other_frames_and_restoration':'pixel-identical'}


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
    shutil.copyfile(ROOT/'examples/control/C02.tif',inputs/'C02.tif')
    cli('export',ROOT/'evidence/field/recipe.json',work/'real'); real=same(ROOT/'evidence/field/positive-01.tif',work/'real/positive-01.tif')
    return {'black_regression':black_regression(work),'trial_replay':trial_replay(work),'bad_lock':bad,'corrected_decisions':[e['status'] for e in detail], 'C03_sensor_light_pixels_RGB':detail[2]['counts']['sensor_light'],'reopened_pixel_sha256':digests,'field_pixel_sha256':real,'exception_and_source_change_tests':'passed'}

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp: print(json.dumps(verify(Path(tmp)),indent=2))
