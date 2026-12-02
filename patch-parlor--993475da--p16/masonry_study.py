"""Paired brick study on the physical sample scale, including actual cross-seam jump."""
import json
from pathlib import Path
import platform
import time

import numpy as np
from PIL import Image

import patch_parlor as pp

ROOT=Path(__file__).resolve().parent
LAGS=(1,4,8,16,24,32,35,40,48,49,64,70)
SEEDS=(17,29,101,148,207)


def descriptors(rgb):
    gray=np.mean(rgb,axis=2)
    curves=[]
    for strip in (gray,gray.T):
        curves.extend(np.mean((strip[lag:]-strip[:-lag])**2)/(2*np.var(gray)) for lag in LAGS)
    # Narrow bright ridges with a contrasting neighbor are a proxy for the mortar lines.
    center=gray[:,3:-3]
    ridges=(center>135) & (center - np.minimum(gray[:,:-6],gray[:,6:])>30)
    persistence=[]
    for dy in (8,16,32):
        first=ridges[:-dy,2:-2]
        below=ridges[dy:]
        nearby=np.logical_or.reduce([below[:,i:i+first.shape[1]] for i in range(5)])
        persistence.append(float(np.count_nonzero(first & nearby)/np.count_nonzero(first)))
    return np.array(curves),persistence


def hard_paste(src,trace):
    cfg=trace['settings']
    image=np.empty((cfg['height'],cfg['width'],3),np.uint8)
    owners=np.empty(image.shape[:2],np.int32)
    for index,step in enumerate(trace['placements']):
        x,y=step['xy']
        w,h=step['size']
        sx,sy=step['source_xy']
        image[y:y+h,x:x+w]=src[sy:sy+h,sx:sx+w]
        owners[y:y+h,x:x+w]=index
    return image,owners


def measure(image,src_curve,jump):
    curve,ridges=descriptors(image)
    return {'mean_cross_boundary_abs_rgb':jump,'ridge_persistence_8_16_32':ridges,
            'source_semivariogram_rmse':float(np.mean((curve-src_curve)**2)**0.5),
            'mean_gray':float(image.mean()),'semivariogram_y_then_x':curve.tolist()}


def study():
    src=pp.read_source(ROOT/'samples/brick.png')
    base_curve,base_ridges=descriptors(src)
    records=[]
    for seed in SEEDS:
        common=dict(width=460,height=264,patch=100,overlap=32,candidates=700,seed=seed)
        row={'seed':seed}
        baseline_digest=None
        for label,search,lattice in (('sampled','sampled','off'),
                                     ('sampled_phase','sampled','auto'),
                                     ('exhaustive','exhaustive','off'),
                                     ('exhaustive_phase','exhaustive','auto')):
            cfg=pp.Settings(**common,search=search,lattice=lattice)
            start=time.monotonic()
            r=pp.quilt(src,cfg)
            elapsed=time.monotonic()-start
            t=r.trace
            if baseline_digest is None:
                baseline_digest=t['naive']['rgb_sha256']
                row['random_paste']=measure(r.naive,base_curve,t['naive']['mean_junction_rgb_jump'])
            assert t['naive']['rgb_sha256']==baseline_digest
            replay=pp.replay(src,t)
            assert np.array_equal(r.image,replay)
            steps=t['placements']
            hard,owners=hard_paste(src,t)
            row[label]=measure(r.image,base_curve,t['quilt']['mean_junction_rgb_jump'])
            row[label].update({'wall_seconds':elapsed,'scored_candidates':sum(s['candidates'] for s in steps),
                               'overlap_ssd_sum':sum(s['chosen_ssd'] for s in steps),
                               'cut_ssd_sum':sum(s['cut']['ssd'] for s in steps),
                               'source_origins':len({tuple(s['source_xy']) for s in steps}),
                               'output_rgb_sha256':t['quilt']['rgb_sha256'],
                               'periods_xy':t.get('lattice_period_xy'),
                               'same_positions_hard_paste':measure(hard,base_curve,pp.junction_stats(hard,owners)['mean_junction_rgb_jump'])})
            if seed==17 and label in ('exhaustive','exhaustive_phase'):
                name = 'brick-guided' if lattice=='auto' else 'brick-exhaustive'
                bundle=ROOT/'examples'/name
                for name,image in [('quilt',r.image),('naive',r.naive),('seams',pp.overlay(r))]:
                    with Image.open(bundle/f'{name}.png') as checked:
                        assert np.array_equal(image,np.asarray(checked))
                assert json.loads((bundle/'trace.json').read_text())==t
        records.append(row)
    return {'environment':{'python':platform.python_version(),'numpy':np.__version__},
            'input_sha256':pp.identity(src)['rgb_sha256'],'axis_lags':LAGS,
            'source':{'mean_gray':float(src.mean()),'ridge_persistence_8_16_32':base_ridges,
                      'semivariogram_y_then_x':base_curve.tolist()},
            'results':records}


if __name__=='__main__':
    print(json.dumps(study(),indent=2))
