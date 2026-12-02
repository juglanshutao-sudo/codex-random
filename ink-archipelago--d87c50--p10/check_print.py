"""Measure touching dark principal marks in physical-size 300 dpi proofs."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import label, map_coordinates
from scipy.spatial import cKDTree

from terrain import terrain, sampled_mass, initial_sites, relax

NS = '{http://www.w3.org/2000/svg}'
PLATE_ARGS = ['--plate','skerries','--seed','28','--tide','.49','--sites','3600']
ROOT = Path(__file__).resolve().parent


def pull(stage, rev):
    out = stage / str(rev)
    subprocess.run([sys.executable,str(ROOT/'edition.py'),*PLATE_ARGS,'--format-version',str(rev),
                    '--out',str(out),'--png','--dpi','300'],check=True,stdout=subprocess.DEVNULL)
    return next(out.glob('*.svg')), next(out.glob('*.png'))


def baseline_centers(svg, sites, paired):
    # Parse the actual rounded Béziers from the SVG to avoid relying on an
    # author's clipping/scaling diagnostics. Only the etching ink is proofed.
    root = ET.parse(svg).getroot()
    dark_path = next(p for p in root.iter(NS+'path') if p.get('fill')=='#393d3d')
    pattern = r'M([-\d.]+),([-\d.]+)Q[-\d.]+,[-\d.]+ ([-\d.]+),([-\d.]+)'
    ends = np.array(re.findall(pattern,dark_path.get('d')),dtype=float)
    midpoint = (ends[:,:2]+ends[:,2:])/2
    distance, index = cKDTree(sites).query(midpoint)
    # Subpaths are emitted in site order for each ink. A site on a shaded
    # interior slope receives a second stroke, which might cross a different
    # primary center on the uncorrected V1 sheet.
    primary_indices=[]
    cursor=0
    previous_site=-1
    while cursor < len(midpoint):
        site=index[cursor]
        assert distance[cursor] <= .071 and site > previous_site
        primary_indices.append(cursor)
        previous_site=site
        cursor += 2 if paired[site] else 1
    assert cursor==len(midpoint)
    return midpoint[primary_indices]


def measure(svg,stage,centers):
    root=ET.parse(svg).getroot()
    dark_path=next(p for p in root.iter(NS+'path') if p.get('fill')=='#393d3d')
    mask_file = stage/'ink.svg'
    mask_file.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="162.5mm" viewBox="0 0 840 650">'
                         + ET.tostring(dark_path,encoding='unicode')+'</svg>')
    png = stage/'ink.png'
    subprocess.run(['inkscape',str(mask_file),'--export-dpi=300',f'--export-filename={png}'],check=True,
                   stdout=subprocess.DEVNULL)
    with Image.open(png) as ink:
        alpha = np.asarray(ink.convert('RGBA'))[:,:,3]
    components,_ = label(alpha>=128,structure=np.ones((3,3),dtype=int))
    xy = np.floor(centers * (300/25.4*.25)).astype(int)
    groups = components[xy[:,1],xy[:,0]]
    frequency = np.bincount(groups)
    return {'principal_centers':len(centers),'centers_below_half_coverage':int((groups==0).sum()),
            'centers_in_shared_components':int(frequency[1:][frequency[1:]>1].sum()),
            'worst_component_center_count':int(frequency[1:].max()),
            'dark_coverage_pixels':int(np.count_nonzero(alpha>=128))}


def run(proof_path=None):
    x,y,z=terrain(28,'skerries')
    samples,w,shadow=sampled_mass(x,y,z,.49)
    sites,_=relax(samples,w,initial_sites(samples,w,3600,28),16)
    grid_pos=[sites[:,1]/2,sites[:,0]/2]
    paired=(map_coordinates(z,grid_pos,order=1)>.59) & (map_coordinates(shadow,grid_pos,order=1)>.33)
    records={}
    crops=[]
    with TemporaryDirectory() as tmp:
        scratch=Path(tmp)
        for rev in (1,3):
            svg,png=pull(scratch,rev)
            if rev==1:
                centers=baseline_centers(svg,sites,paired)
            info=measure(svg,scratch,centers)
            with Image.open(png) as im:
                assert im.size==(2835,2539) and all(abs(d-300)<.02 for d in im.info['dpi'])
                info['proof_pixels']=list(im.size)
                # Same northeast-ridge rectangle in both complete page proofs.
                rect=(1755,740,2315,1020)
                crops.append(im.convert('RGB').crop(rect))
            records[f'v{rev}']=info
        first,last=records['v1'],records['v3']
        assert first['principal_centers']==last['principal_centers']
        assert last['centers_in_shared_components'] <= .25*first['centers_in_shared_components']
        assert last['centers_below_half_coverage'] < .01*last['principal_centers']
        if proof_path:
            image=Image.new('RGB',(1150,347),'#f4eada')
            draw=ImageDraw.Draw(image)
            font=ImageFont.load_default(size=18)
            for i,crop in enumerate(crops):
                left=10+570*i
                image.paste(crop,(left,45))
                draw.text((left,12),f'Outer Skerries / V{(1,3)[i]} / 300 dpi',font=font,fill='#393d3d')
            image.save(proof_path)
    return records


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--proof',type=Path,help='save side-by-side actual page crops')
    print(json.dumps(run(p.parse_args().proof),indent=2))
