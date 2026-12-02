"""Calibrate an explicit manual-review policy on untouched Unicode/outline groups."""
import hashlib
import math
from collections import defaultdict

import numpy as np

from markseat_model import predict

BANDS=('near','medium','far')
MIN_GROUPS=8


def partition(rows):
    fitting=[]
    calibration=[]
    for row in rows:
        seed=('calibration/'+row['split_group']).encode()
        bucket=int.from_bytes(hashlib.sha256(seed).digest()[:4],'big')%4
        (calibration if bucket==0 else fitting).append(row)
    if not calibration:
        raise ValueError('review policy requires independent calibration groups')
    return fitting,calibration


def candidates(model,x,base):
    geom=np.rint(base).astype(int)
    learned=np.rint(predict(model,x,base)).astype(int)
    return geom,learned


def band_for(delta):
    if delta<=.015:
        return BANDS[0]
    if delta<=.05:
        return BANDS[1]
    return BANDS[2]


def observe(model, row, upm):
    geom,learned=candidates(model,row['X'],row['base'])
    target=np.array(row['target'])
    delta=float(np.linalg.norm(learned-geom))/upm
    return dict(glyph=row['glyph'],group=row.get('split_group',row['group']),band=band_for(delta),
                delta_em=delta,geometry_em=float(np.linalg.norm(geom-target))/upm,
                model_em=float(np.linalg.norm(learned-target))/upm)


def calibrate(model,rows,upm,tolerance):
    if not math.isfinite(tolerance) or tolerance<=0:
        raise ValueError('review tolerance must be finite and positive')
    raw=[observe(model,r,upm) for r in rows]
    bins={}
    for name in BANDS:
        groups=defaultdict(list)
        for r in raw:
            if r['band']==name:
                groups[r['group']].append(r)
        item=dict(groups=len(groups),glyphs=sum(map(len,groups.values())),method='geometry',tail_em=None)
        if groups:
            for method in ('geometry','model'):
                key=method+'_em'
                item[key]=float(np.mean([np.mean([r[key] for r in values]) for values in groups.values()]))
            method=min(('geometry','model'),key=lambda m:item[m+'_em'])
            maxima=[max(r[method+'_em'] for r in values) for values in groups.values()]
            item.update(method=method,tail_em=float(np.quantile(maxima,.8,method='higher')))
        bins[name]=item
    x=np.array([r['X'] for r in model['refs']])
    policy=dict(tolerance_em=tolerance,bins=bins,lower=x.min(axis=0).tolist(),upper=x.max(axis=0).tolist(),
                fit_groups=len({r['split_group'] for r in model['refs']}),
                calibration_groups=len({r['group'] for r in raw}),calibration_glyphs=len(raw))
    return policy,raw


def decision(policy,delta,features,glyph,ligature=False,tolerance=None):
    band=band_for(delta)
    c=policy['bins'][band]
    limit=policy['tolerance_em'] if tolerance is None else tolerance
    reasons=[]
    if c['groups']<MIN_GROUPS:
        reasons.append('few calibration groups')
    if c['tail_em'] is not None and c['tail_em']>limit:
        reasons.append('calibration tail exceeds tolerance')
    x=np.asarray(features)
    if (x<policy['lower']).any() or (x>policy['upper']).any():
        reasons.append('outside training feature range')
    if ligature or '_' in glyph:
        reasons.append('ligature: inspect multiple visual centers')
    return dict(band=band,disagreement_em=delta,method=c['method'],
                calibration_groups=c['groups'],tail_em=c['tail_em'],
                tolerance_em=limit,review_first=bool(reasons),reasons=reasons)


def audit(model,rows,upm,tolerance):
    result=[]
    policy=model['review_policy']
    for row in rows:
        obs=observe(model,row,upm)
        rec=decision(policy,obs['delta_em'],row['X'],row['glyph'],ligature=row.get('ligature',False),tolerance=tolerance)
        err=obs[rec['method']+'_em']
        result.append(dict(**obs,recommendation=rec['method'],review_first=rec['review_first'],
                           reasons=rec['reasons'],selected_error_em=err,exceeds=err>tolerance))
    if not result:
        raise ValueError('no glyphs for review policy audit')
    first=[r for r in result if r['review_first']]
    lower=[r for r in result if not r['review_first']]
    def stats(records):
        if not records:
            return dict(count=0,above_tolerance=0,mean_em=None,p90_em=None)
        errors=[r['selected_error_em'] for r in records]
        return dict(count=len(records),above_tolerance=sum(r['exceeds'] for r in records),
                    mean_em=float(np.mean(errors)),p90_em=float(np.quantile(errors,.9)))
    info=dict(tolerance_em=tolerance,total=stats(result),review_first=stats(first),lower_priority=stats(lower),
              always_geometry_mean_em=float(np.mean([r['geometry_em'] for r in result])),
              always_model_mean_em=float(np.mean([r['model_em'] for r in result])))
    return info,result
