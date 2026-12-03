#!/usr/bin/env python3
"""Repeat the two full CLI jobs, then check physical dimensions and independent ray hits."""
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import os
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
from pypdf import PdfReader
from optics import Camera
from research.probe import nearest
from fold import read_config
from research.check_revision import check_eye, check_search

ROOT=Path(__file__).resolve().parent

def run(*args,okay=True):
    result=subprocess.run([sys.executable,str(ROOT/'fold.py'),*map(str,args)],capture_output=True,text=True,
                          env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    if result.returncode!=(0 if okay else 2):
        raise AssertionError((result.returncode,result.stdout,result.stderr))
    return result

def check_pdf(job,cfg):
    reader=PdfReader(job/'print.pdf')
    assert len(reader.pages)==2
    for page in reader.pages:
        w,h=(float(page.mediabox.width)*25.4/72,float(page.mediabox.height)*25.4/72)
        wh=(297,210) if cfg['paper']=='A4' else (279.4,215.9)
        assert np.allclose([w,h],wh,atol=0.002)
        ops=page.get_contents().operations
        lengths=[]
        for (arg,op),(args2,op2) in zip(ops,ops[1:]):
            if op==b'm' and op2==b'l' and abs(float(arg[1])-float(args2[1]))<0.0001:
                lengths.append(abs(float(arg[0])-float(args2[0]))*25.4/72)
        assert any(abs(length-50)<0.001 for length in lengths)
    page=reader.pages[0]
    matrices=[np.array(args[:4],float)*25.4/72 for args,op in page.get_contents().operations if op==b'cm']
    assert any(np.allclose(m,[cfg['faces']*cfg['face_mm'],0,0,cfg['height_mm']],atol=.002) for m in matrices)
    # The PDF's actual ink and the file reprojected by the simulator must agree pixel for pixel.
    embedded=page.images[0].image.convert('RGB')
    with Image.open(job/'ink.png') as ink:assert np.array_equal(embedded,ink)

def check_rays():
    tested=0
    for geom in ('coast','near'):
        cfg=read_config(ROOT/f'examples/{geom}.json')
        for delta in (-5,0,5):
            rad=math.radians(cfg['angle_deg']+delta)
            # Independent vertex construction and baseline-line intersection from V0.
            verts=[((i-cfg['faces']/2)*cfg['face_mm']*math.cos(rad),
                    (i%2)*cfg['face_mm']*math.sin(rad)) for i in range(cfg['faces']+1)]
            for side in ('left','right'):
                ex,ez=cfg[side]
                camera=Camera((ex,ez))
                baseline=np.linspace(-110.135,110.175,401)
                u,_=camera.project(np.column_stack([baseline,np.zeros_like(baseline)]))
                depth,face,f,front=camera.hit(u,np.array(verts))
                for j,x in enumerate(baseline):
                    hits=nearest(ex,ez,x,verts)
                    if not hits:assert face[j]==-1
                    else:
                        t,i,frac=hits[0]
                        a,b=verts[i],verts[i+1]
                        orientation=-(b[1]-a[1])*(ex-a[0])+(b[0]-a[0])*(ez-a[1])
                        assert front[j]==(orientation>0)
                        assert i==face[j] and abs(frac-f[j])<1e-8
                        expected=t*np.dot(np.array([x-ex,-ez]),camera.forward)
                        assert abs(expected-depth[j])<1e-7
                    tested+=1
    return tested

def check_bands(tmp):
    colors=np.array([[227,60,42],[248,186,71],[48,147,112],[36,78,151]],np.uint8)
    for k,key in enumerate(('left','right')):
        bands=np.repeat(colors if k==0 else colors[::-1],100,axis=0)
        arr=np.tile(bands,(300,1,1))
        arr[:30]=[255,255,255];arr[-30:]=[0,0,0]
        Image.fromarray(arr).save(tmp/f'{key}.png')
    job=tmp/'bands';run('--left',tmp/'left.png','--right',tmp/'right.png','--out',job)
    for k,key in enumerate(('left','right')):
        im=np.array(Image.open(job/f'{key}-view.png'))
        h,w=im.shape[:2]
        # Full input is fitted upright in the camera's central aperture.
        np.testing.assert_equal(im[h//2,(w*np.array([.2,.4,.6,.8])).astype(int)],colors if k==0 else colors[::-1])
        assert np.all(im[int(.06*h),w//2]==255)
        assert np.all(im[int(.94*h),w//2]==0)

def main():
    count=check_rays()
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for geom in ('coast','near'):
            cfg=read_config(ROOT/f'examples/{geom}.json')
            job=tmp/geom
            run('--job',ROOT/f'examples/{geom}.json','--out',job)
            check_pdf(job,cfg)
            check_eye(job,cfg)
            report=json.loads((job/'report.json').read_text())
            flat=report['flat_area_pct']
            assert abs(sum(flat.values())-100)<1e-8
            assert len(report['views'])==6
            assert all((job/r['image']).is_file() for r in report['views'])
            with (job/'segments.csv').open() as f:
                rows=list(csv.DictReader(f))
            for i in range(cfg['faces']):
                ranges=[(float(r['start_mm_within_face']),float(r['end_mm_within_face'])) for r in rows if int(r['face_one_based'])==i+1]
                assert ranges[0][0]==0 and ranges[-1][1]==cfg['face_mm']
                assert all(a[1]==b[0] for a,b in zip(ranges,ranges[1:]))
            nominal=[v for v in report['views'] if v['fold_delta_deg']==0]
            if geom=='coast':
                assert all(v['mean_abs_rgb_error_0_255']<2 and v['wrong_source_pct']==0 for v in nominal)
                assert flat['neither']>10
                for file in ('ink.png','left-view.png','right-view.png'):
                    assert np.array_equal(Image.open(job/file),Image.open(ROOT/'demo'/file))
                digest=hashlib.sha256((job/'print.pdf').read_bytes()).digest()
                run('--out',job,okay=False)
                assert hashlib.sha256((job/'print.pdf').read_bytes()).digest()==digest
            else:
                assert flat['both']>50 and all(v['wrong_source_pct']>10 for v in nominal)
            print(f'{geom}: physical calibration 50 mm, embedded ink equals PNG, two correct page sizes, six proofs')
        check_search(ROOT,tmp,run)
        print("Grid minimum, infeasible bounds, doubled stations, 50 eye positions/job and independent displaced rays passed.")
        check_bands(tmp)
        invalid=tmp/'bad.json';invalid.write_text(json.dumps({**cfg,'faces':5}))
        run('--job',invalid,'--out',tmp/'failed',okay=False)
        assert not (tmp/'failed').exists()
    print(f'{count} independent nearest-hit rays passed. Colour-band left/right, up/down, rejection and output protection passed.')

if __name__=='__main__':main()
