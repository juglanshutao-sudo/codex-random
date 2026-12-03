"""Independent scalar eye-displacement checks against the stored angular aperture and printed owner map."""
import csv
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image
from pypdf import PdfReader
from research.probe import nearest
from stations import grid

def check_eye(job,cfg):
    report=json.loads((job/'report.json').read_text())
    with (job/'eye-grid.csv').open() as file:rows=list(csv.DictReader(file))
    assert len(rows)==50
    cols=report['texels_per_face'];owners=np.full(cfg['faces']*cols,-1)
    with (job/'segments.csv').open() as file:
        for r in csv.DictReader(file):
            face=int(r['face_one_based'])-1
            a=round(float(r['start_mm_within_face'])/cfg['face_mm']*cols)
            b=round(float(r['end_mm_within_face'])/cfg['face_mm']*cols)
            owners[face*cols+a:face*cols+b]=int(r['printed_source']=='right')
    assert np.all(owners>=0)
    a=math.radians(cfg['angle_deg'])
    verts=[((i-cfg['faces']/2)*cfg['face_mm']*math.cos(a),i%2*cfg['face_mm']*math.sin(a)) for i in range(cfg['faces']+1)]
    for k,side in enumerate(('left','right')):
        subset=[r for r in rows if r['station']==side]
        assert len({(r['dx_mm'],r['dz_mm']) for r in subset})==25
        assert max(float(r['mean_abs_rgb_error_0_255']) for r in subset)==report['eye_placement']['worst_by_mean_abs_rgb_error'][side]['mean_abs_rgb_error_0_255']
        assert (job/f'{side}-misplaced.png').is_file()
        centre=next(r for r in subset if int(r['dx_mm'])==0 and int(r['dz_mm'])==0)
        nominal=next(r for r in report['views'] if r['station']==side and r['fold_delta_deg']==0)
        for measure in ('wrong_source_pct','outside_sheet_pct','mean_abs_rgb_error_0_255'):
            assert abs(float(centre[measure])-nominal[measure])<1e-10
        for dx,dz in [(-10,-10),(0,0),(10,5)]:
            row=next(r for r in subset if int(r['dx_mm'])==dx and int(r['dz_mm'])==dz)
            ex,ez=cfg[side][0]+dx,cfg[side][1]+dz
            camlen=math.hypot(ex,ez)
            aperture=report['apertures'][side];lo,hi,vh=map(aperture.get,['u_min','u_max','v_half'])
            ratio=(hi-lo)/(2*vh);ww=round(800*min(1,ratio));hh=round(800*min(1,1/ratio))
            vv=(1-2*(np.arange(hh)+.5)/hh)*vh
            wrong=misses=0
            for j in range(ww):
                u=lo+(j+.5)/ww*(hi-lo)
                rx=(-ex+u*ez)/camlen;rz=(-ez-u*ex)/camlen
                baseline=ex-ez*rx/rz
                hits=nearest(ex,ez,baseline,verts)
                if not hits:misses+=hh;continue
                t,face,local=hits[0]
                depth=-ez*t/rz
                in_height=int(np.count_nonzero(abs(vv*depth)<=cfg['height_mm']/2))
                misses+=hh-in_height
                aa,bb=verts[face:face+2]
                orient=(bb[0]-aa[0])*(ez-aa[1])-(bb[1]-aa[1])*(ex-aa[0])
                ix=face*cols+min(cols-1,int(local*cols))
                if orient>0 and owners[ix]!=k:wrong+=in_height
            assert abs(100*wrong/(ww*hh)-float(row['wrong_source_pct']))<1e-8
            assert abs(100*misses/(ww*hh)-float(row['outside_sheet_pct']))<1e-8
    assert len(PdfReader(job/'placement.pdf').pages)==1

def check_search(root,tmp,run):
    def load(p):return json.loads(p.read_text())
    near=load(root/'examples/near.json')
    report,candidates,selected=grid(near,125,5,1)
    assert len(candidates)==676 and report['feasible_pairs']==139
    winner=report['minimum_motion'];distance=winner['left_move_mm']+winner['right_move_mm']
    assert distance==145 and selected==load(root/'evidence/near-search/selected.json')
    assert not any(r['meets_target'] and r['left_move_mm']+r['right_move_mm']<distance for r in candidates)
    assert grid(load(root/'examples/coast.json'),125,5,1)[0]['minimum_motion']['right_move_mm']==0
    assert grid(near,5,5,0)[2] is None
    # Use the full, input-dependent print renderer to check the geometric search score.
    for name,cfg,expected in [('chosen',selected,[.625,.625]),('doubled',{**near,'left':[-182,160],'right':[230,174]},[0,.125])]:
        path=tmp/(name+'.json');path.write_text(json.dumps(cfg))
        job=tmp/name;run('--job',path,'--out',job)
        full=load(job/'report.json')
        actual=[r['wrong_source_pct'] for r in full['views'] if r['fold_delta_deg']==0]
        assert actual==expected
        if name=='chosen':check_eye(job,cfg)
