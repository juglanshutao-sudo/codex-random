"""Calibrate a two-ink rectangular Lab table and invert printable byte recipes."""
import csv
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from colorimetry import de00


def load_condition(path):
    cfg = json.loads(Path(path).read_text(encoding='utf8'))
    required = ('id', 'source_kind', 'press', 'paper', 'print_order', 'measurement')
    if not isinstance(cfg, dict) or any(not isinstance(cfg.get(k), str) or not cfg[k].strip() for k in required):
        raise ValueError('纸墨条件缺少必填文本字段')
    inks = cfg.get('inks')
    if not isinstance(inks, list) or len(inks)!=2 or not all(isinstance(n,str) and n.strip() for n in inks) or inks[0]==inks[1]:
        raise ValueError('inks 必须列出两种不同的墨')
    if cfg.get('illuminant')!='D50' or cfg.get('observer')!='2deg':
        raise ValueError('色卡须为 D50 / 2deg Lab')
    if cfg['source_kind'] not in ('studio_measurement','public_characterization','synthetic'):
        raise ValueError('不认识的 source_kind')
    return cfg


def load_rows(path, condition):
    fields = {'condition','patch','role','first_pct','second_pct','L','a','b'}
    rows, ids = [], set()
    with Path(path).open(encoding='utf-8-sig',newline='') as data:
        reader = csv.DictReader(data)
        header = reader.fieldnames or []
        if len(header) != len(set(header)):
            raise ValueError("测量 CSV 的列名重复，无法确定测值来源")
        if not fields.issubset(header):
            raise ValueError('CSV 缺少字段')
        for line,r in enumerate(reader,2):
            if None in r:
                raise ValueError(f'第 {line} 行有多余列')
            if r['condition']!=condition['id'] or r['role'] not in ('fit','holdout','repeat'):
                raise ValueError(f'第 {line} 行条件或角色错误')
            if not r['patch'] or r['patch'] in ids:
                raise ValueError(f'第 {line} 行色块标识为空或重复')
            ids.add(r['patch'])
            try:
                n = [float(r[k]) for k in ('first_pct','second_pct','L','a','b')]
            except (ValueError,TypeError) as exc:
                raise ValueError(f'第 {line} 行覆盖率或 Lab 缺少数值') from exc
            if not np.isfinite(n).all() or not all(0<=v<=100 for v in n[:3]) or any(abs(v)>200 for v in n[3:]):
                raise ValueError(f'第 {line} 行覆盖率或 Lab 超界')
            rows.append((r['role'], tuple(n[:2]), n[2:], r['patch']))
    return rows


class Model:
    def __init__(self, condition_path, chart_path):
        self.condition = load_condition(condition_path)
        self.rows = load_rows(chart_path,self.condition)
        train = {xy:lab for role,xy,lab,_ in self.rows if role=='fit'}
        if len(train)!=sum(role=='fit' for role,*_ in self.rows):
            raise ValueError('同一拟合位置出现多次；独立复印样请用 repeat')
        self.axes = [sorted({xy[i] for xy in train}) for i in (0,1)]
        if any(len(a)<2 or a[0]!=0 or a[-1]!=100 for a in self.axes) or len(train)!=len(self.axes[0])*len(self.axes[1]):
            raise ValueError('拟合色卡须含两轴 0% 与 100% 边界及完整矩形网格')
        held = [xy for role,xy,_,_ in self.rows if role=='holdout']
        if len(set(held))!=len(held) or set(held)&set(train):
            raise ValueError('留出位置须唯一且与拟合位置互斥')
        if any(xy not in set(held)|set(train) for role,xy,_,_ in self.rows if role=='repeat'):
            raise ValueError('复印样须对应已记录的拟合或留出位置')
        grid = np.array([[train[x,y] for y in self.axes[1]] for x in self.axes[0]])
        self.predict = RegularGridInterpolator(self.axes,grid,bounds_error=True)

    def palette(self, levels, limit):
        if not 2<=levels<=65 or not 0<=limit<=200:
            raise ValueError('levels 取 2–65，总墨量取 0–200%')
        axis = np.rint(np.linspace(0,255,levels)).astype(np.int16)
        recipes = np.stack(np.meshgrid(axis,axis,indexing='ij'),axis=-1).reshape(-1,2)
        recipes = recipes[recipes.sum(axis=1)*100<=limit*255+1e-9]
        # Stable order resolves identical error at identical ink load.
        recipes = recipes[np.argsort(recipes.sum(axis=1),kind='stable')]
        return recipes, self.predict(recipes.astype(float)*(100/255))


def invert(lab, recipes, palette, tolerance):
    """Bounded chunks. First minimize load within tolerance, then ΔE for equal load."""
    nearest = np.empty(len(lab))
    chosen = np.empty(len(lab),dtype=np.int32)
    load = recipes.sum(axis=1)
    chunk = max(1,65536//len(recipes))
    for start in range(0,len(lab),chunk):
        block = lab[start:start+chunk]
        dist = de00(block[:,None,:],palette[None,:,:])
        best = dist.min(axis=1)
        allowed = dist <= best[:,None] + tolerance
        min_load = np.where(allowed, load, 511).min(axis=1)
        result = np.where(allowed & (load==min_load[:,None]),dist,np.inf).argmin(axis=1)
        nearest[start:start+len(block)] = best
        chosen[start:start+len(block)] = result
    return chosen,nearest


def smooth_indices(index, target, nearest, recipes, palette, tolerance):
    """Single synchronous pass. Similar neighbors vote only inside the exact error bound."""
    padding = np.pad(index,1,mode='edge')
    labpad = np.pad(target,((1,1),(1,1),(0,0)),mode='edge')
    h,w = index.shape
    others = []
    mean = recipes[index].astype(float)
    count = np.ones(index.shape)
    for y,x in [(0,1),(1,0),(1,2),(2,1)]:
        indices = padding[y:y+h,x:x+w]
        similar = np.linalg.norm(labpad[y:y+h,x:x+w]-target,axis=-1)<=8
        others.append((indices,similar))
        mean += recipes[indices]*similar[...,None]
        count += similar
    mean /= count[...,None]
    result = index.copy()
    score = np.sum((recipes[index]-mean)**2,axis=-1)
    for indices,similar in others:
        distance = ((recipes[indices]-mean)**2).sum(axis=-1)
        trial = similar & (distance<score)
        if not trial.any():
            continue
        loc = np.where(trial)
        allowed = de00(target[loc],palette[indices[loc]]) <= nearest[loc]+tolerance
        loc = tuple(v[allowed] for v in loc)
        result[loc] = indices[loc]
        score[loc] = distance[loc]
    return result


def stats(values):
    values = np.asarray(values)
    if not values.size:
        return None
    return {'n':int(values.size),'median':float(np.median(values)),
            'p95':float(np.percentile(values,95)), 'max':float(np.max(values))}


def validation(model):
    lookup = {xy:lab for role,xy,lab,_ in model.rows if role!='repeat'}
    hold = [(xy,lab) for role,xy,lab,_ in model.rows if role=='holdout']
    reps = [(xy,lab) for role,xy,lab,_ in model.rows if role=='repeat']
    return {'fit_count':sum(role=='fit' for role,*_ in model.rows),
            'forward_heldout_de00':stats([float(de00(model.predict([xy])[0],lab)) for xy,lab in hold]),
            'independent_repeat_de00':stats([float(de00(lookup[xy],lab)) for xy,lab in reps])}
