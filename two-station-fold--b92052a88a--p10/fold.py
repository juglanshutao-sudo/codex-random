#!/usr/bin/env python3
"""Produce a two-station folded print, a mounting base and numerical proofs."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
import numpy as np
from PIL import Image, ImageOps
from optics import design, view, source_pixels, PIXELS_PER_MM
from printkit import kit, PAPERS
from placement import study, LONGEST, OFFSETS

ROOT=Path(__file__).resolve().parent
DEFAULT=ROOT/'examples/coast.json'
SOURCE_NAMES=('left.png','right.png')

def read_config(path):
    cfg=json.loads(path.read_text())
    fields={'paper','faces','face_mm','height_mm','angle_deg','left','right'}
    if not isinstance(cfg,dict) or set(cfg)!=fields:
        raise ValueError('Job keys must be exactly '+', '.join(sorted(fields)))
    if cfg['paper'] not in PAPERS: raise ValueError('Paper must be A4 or Letter.')
    if type(cfg['faces'])!=int or not 4<=cfg['faces']<=32 or cfg['faces']%2:
        raise ValueError('Use an even number of faces from 4 to 32.')
    def number(val,lo,hi,name):
        if type(val) not in (int,float) or not math.isfinite(val) or not lo<=val<=hi:
            raise ValueError(f'{name} must be a finite number from {lo} to {hi}.')
    for key,lo,hi in [('face_mm',5,25),('height_mm',25,110),('angle_deg',15,75)]:
        number(cfg[key],lo,hi,key)
    if cfg['faces']*cfg['face_mm']>PAPERS[cfg['paper']][0]-30:
        raise ValueError('Unfolded width plus 30 mm of margins must fit the paper.')
    for key in ('left','right'):
        pair=cfg[key]
        if not isinstance(pair,list) or len(pair)!=2:raise ValueError(key+' station needs [x, z] in mm.')
        number(pair[0],-3000 if key=='left' else 5,-5 if key=='left' else 3000,key+' x')
        number(pair[1],80,3000,key+' z')
    return cfg

def read_image(path):
    with Image.open(path) as im:
        if im.format!='PNG':raise ValueError(f'{path.name} must contain a PNG image.')
        if max(im.size)>8192 or im.width*im.height>16000000:
            raise ValueError('Maximum image dimensions: 8192 px per side and 16 megapixels.')
        if im.width<2 or im.height<2:raise ValueError('Each image side must contain at least two pixels.')
        fg=ImageOps.exif_transpose(im).convert('RGBA')
        bg=Image.new('RGBA',fg.size,(248,244,231,255))
        bg.alpha_composite(fg)
        return np.asarray(bg.convert('RGB'))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_job(cfg,paths,dest):
    images=[read_image(path) for path in paths]
    strip,codes,owners,cameras,frames=design(cfg,images)
    worst=study(cfg,strip,owners,frames,images,dest)
    kit(dest/'print.pdf',cfg,strip,worst)
    Image.fromarray(strip).save(dest/'ink.png')
    (dest/'job.json').write_text(json.dumps(cfg,indent=2)+'\n')
    for p,n in zip(paths,SOURCE_NAMES):shutil.copyfile(p,dest/n)
    counts=np.bincount(codes,minlength=4)
    report={'model':'centred pinhole / opaque zero-thickness paper / rectangular safe aperture',
            'texels_per_face':len(codes)//cfg['faces'],'nominal_pixels_per_mm':PIXELS_PER_MM,
            'flat_area_pct':dict(zip(('neither','left_only','right_only','both'),(100*counts/len(codes)).tolist())),
            'source_sha256':{n:digest(dest/n) for n in SOURCE_NAMES},
            'apertures':{},'views':[],
            'eye_placement':{'offsets_mm_each_axis':OFFSETS,'longest_pixels':LONGEST,
                             'worst_by_mean_abs_rgb_error':worst}}
    labels=('neither','left_only','right_only','both')
    cols=len(codes)//cfg['faces']
    with (dest/'segments.csv').open('w',newline='') as fp:
        writer=csv.writer(fp)
        writer.writerow(('face_one_based','start_mm_within_face','end_mm_within_face','stations_seeing_ink','printed_source'))
        for i in range(cfg['faces']):
            local=codes[i*cols:(i+1)*cols]
            breaks=np.r_[0,np.nonzero(np.diff(local))[0]+1,cols]
            for a,b in zip(breaks,breaks[1:]):
                writer.writerow((i+1,f'{a*cfg["face_mm"]/cols:.5f}',f'{b*cfg["face_mm"]/cols:.5f}',
                                 labels[local[a]],('left','right')[owners[i*cols+a]]))
    for k,(name,cam,frame) in enumerate(zip(('left','right'),cameras,frames)):
        report['apertures'][name]={'u_min':frame.u0,'u_max':frame.u1,'v_half':frame.vmax}
        for delta in (-5,0,5):
            pixels,metrics,u,v=view(cfg,strip,owners,cam,frame,k,delta)
            expected=source_pixels(images[k],frame,u,v)
            metrics['mean_abs_rgb_error_0_255']=float(np.abs(pixels.astype(int)-expected.astype(int)).mean())
            file=f'{name}-view.png' if delta==0 else f'{name}-angle{delta:+d}.png'
            Image.fromarray(pixels).save(dest/file)
            report['views'].append({'station':name,'fold_delta_deg':delta,'image':file,**metrics})
    (dest/'report.json').write_text(json.dumps(report,indent=2)+'\n')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job',type=Path,default=DEFAULT,help='JSON geometry file')
    parser.add_argument('--left',type=Path,default=ROOT/'examples/beacon.png')
    parser.add_argument('--right',type=Path,default=ROOT/'examples/observatory.png')
    parser.add_argument('--out',type=Path,required=True,help='New output directory')
    args=parser.parse_args(argv)
    try:
        if args.out.exists():raise ValueError('Output directory already exists. Choose a new --out.')
        cfg=read_config(args.job)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as staging:
            dest=Path(staging)/'job';dest.mkdir()
            write_job(cfg,(args.left,args.right),dest)
            os.rename(dest,args.out)
        print('Saved print.pdf, six fold proofs, placement.pdf and eye-grid.csv, job inputs, segments.csv and report.json in',args.out)
    except (ValueError,OSError,TypeError,Image.DecompressionBombError) as exc:
        parser.exit(2,f'fold: {exc}\n')

if __name__=='__main__':main()
