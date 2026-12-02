"""Trees use 17 outline measurements to predict residuals from a geometric default."""
import hashlib
import unicodedata
from collections import defaultdict

import numpy as np
import sklearn
from sklearn.ensemble import ExtraTreesRegressor

from fontio_local import describe

FEATURES=['xmin','xmax','ymin','ymax','advance']+[f'x_{agg}_above_{h}' for h in (25,50,75,90) for agg in ('min','mean','max')]
PARAMS=dict(n_estimators=64,min_samples_leaf=3,random_state=11)


def collect(font, info):
    reverse = {v:k for k,v in font.getBestCmap().items()}
    rows = []
    for glyph, target in info['bases'].items():
        if glyph not in reverse:
            continue
        char=chr(reverse[glyph])
        if not unicodedata.name(char,'').startswith('LATIN '):
            continue
        try:
            features,base,fingerprint=describe(font,glyph)
        except ValueError:
            continue
        group=unicodedata.normalize('NFD',char.casefold())[0]
        rows.append(dict(glyph=glyph,group=group,X=features.tolist(),base=base,target=target,fp=fingerprint))
    return rows


def split(rows):
    # Identical outlines union their Unicode families before assigning any partition.
    parent={r['group']:r['group'] for r in rows}
    def root(x):
        while parent[x]!=x:
            x=parent[x]
        return x
    first={}
    for r in rows:
        g=root(r['group'])
        h=root(first.setdefault(r['fp'],g))
        parent[max(g,h)]=min(g,h)
    buckets=defaultdict(list)
    for r in rows:
        r['split_group']=root(r['group'])
        buckets[r['split_group']].append(r)
    train,test=[],[]
    for group, members in buckets.items():
        is_test=int.from_bytes(hashlib.sha256(group.encode()).digest()[:4],'big')%5==0
        (test if is_test else train).extend(members)
    return train,test,len(buckets)


def fit(rows):
    if len(rows)<10:
        raise ValueError('at least 10 labeled training outlines are required')
    # Identical geometry and metrics should contribute only one fit observation.
    identical=defaultdict(list)
    for r in rows:
        identical[(r['fp'],tuple(r['X']))].append(r)
    observations=list(identical.values())
    x=np.array([same[0]['X'] for same in observations])
    y=np.array([np.median([r['target'] for r in same],axis=0)-same[0]['base'] for same in observations])
    forest=ExtraTreesRegressor(**PARAMS).fit(x,y)
    trees=[]
    for tree in forest.estimators_:
        t=tree.tree_
        trees.append([t.children_left.tolist(),t.children_right.tolist(),t.feature.tolist(),t.threshold.tolist(),t.value[:,:,0].tolist()])
    return dict(features=FEATURES,params=PARAMS,sklearn=sklearn.__version__,trees=trees,refs=rows,unique_training=len(observations))


def predict(model,x,base):
    if model['features']!=FEATURES:
        raise ValueError('feature schema changed; retrain')
    # sklearn applies trees to float32 features.
    x=np.asarray(x,dtype='float32')
    vals=[]
    for left,right,feature,threshold,value in model['trees']:
        n=0
        while left[n]>=0:
            n=left[n] if x[feature[n]]<=threshold[n] else right[n]
        vals.append(value[n])
    return np.mean(vals,axis=0)+base


def evaluate(model,rows):
    if not rows:
        raise ValueError('no held-out outlines for evaluation')
    report=[]
    for r in rows:
        p=predict(model,r['X'],r['base'])
        target=np.asarray(r['target'])
        report.append(dict(glyph=r['glyph'],group=r.get('split_group',r['group']),target=target.tolist(),model_xy=p.tolist(),base_xy=r['base'],
            model_error=float(np.linalg.norm(p-target)),base_error=float(np.linalg.norm(target-r['base']))))
    def stats(k):
        arr=np.array([r[k] for r in report])
        return dict(mean=round(float(np.mean(arr)),3),median=round(float(np.median(arr)),3),p90=round(float(np.quantile(arr,.9)),3),worst=round(float(np.max(arr)),3))
    return dict(count=len(rows),model=stats('model_error'),baseline=stats('base_error'),worst_glyph=max(report,key=lambda r:r['model_error'])['glyph']),report
