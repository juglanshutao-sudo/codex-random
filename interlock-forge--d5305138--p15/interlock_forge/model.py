"""Validated content-addressed recipes, with atomic persistence."""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile

DIRS=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
COLOURS=('#d59837','#287c7a','#c55b45','#526784','#6e8a54','#a06a83','#92734e','#819894')

class RecipeError(ValueError):
    pass

def connected(cells):
    cells=set(map(tuple,cells))
    if not cells:return False
    todo=[next(iter(cells))];seen=set(todo)
    while todo:
        p=todo.pop()
        for d in DIRS:
            q=tuple(p[k]+d[k] for k in range(3))
            if q in cells and q not in seen:seen.add(q);todo.append(q)
    return len(seen)==len(cells)

def fingerprint(r):
    body={k:r[k] for k in ('schema','title','pieces','outline','manufacturing','goals')}
    return hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def validate_recipe(recipe,check_fingerprint=True):
    if not isinstance(recipe,dict):raise RecipeError('recipe: JSON object required')
    r=copy.deepcopy(recipe)
    if type(r.get('schema')) is not int or r['schema']!=1:raise RecipeError('schema: expected integer 1')
    if not isinstance(r.get('title'),str) or not r['title'].strip():raise RecipeError('title: nonempty text required')
    r.setdefault('revision',1);r.setdefault('history',[])
    if type(r['revision']) is not int or r['revision']<1:raise RecipeError('revision: positive integer required')
    if not isinstance(r['history'],list) or any(not isinstance(h,dict) for h in r['history']):raise RecipeError('history: list of revision objects required')
    ps=r.get('pieces')
    if not isinstance(ps,list) or not 2<=len(ps)<=8:raise RecipeError('pieces: 2–8 pieces required')
    occupied=set();ids=set()
    for p in ps:
        if not isinstance(p,dict):raise RecipeError('pieces: each entry must be an object')
        pid=p.get('id')
        if not isinstance(pid,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}',pid) or pid in ids:raise RecipeError(f'piece id {pid!r}: unique safe identifier required')
        ids.add(pid);cells=p.get('cells')
        if not isinstance(cells,list) or not cells:raise RecipeError(f'piece {pid}: nonempty cells required')
        for c in cells:
            if not isinstance(c,(list,tuple)) or len(c)!=3 or any(type(v) is not int or abs(v)>64 for v in c):raise RecipeError(f'piece {pid}: integer triples in [-64,64] required')
        cs=set(map(tuple,cells))
        if len(cs)!=len(cells):raise RecipeError(f'piece {pid}: duplicate voxel')
        if cs&occupied:raise RecipeError(f'piece {pid}: overlaps another piece at {min(cs&occupied)}')
        if not connected(cs):raise RecipeError(f'piece {pid}: not face-connected; edge/corner contact is insufficient')
        if not isinstance(p.get('colour'),str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',p['colour']):raise RecipeError(f'piece {pid}: colour must be #RRGGBB')
        occupied|=cs;p['cells']=[list(c) for c in sorted(cs)]
    if len(occupied)>4096:raise RecipeError('recipe exceeds 4096 logical voxels')
    outline=r.get('outline')
    try:oset=set(map(tuple,outline))
    except (TypeError,ValueError):raise RecipeError('outline: exact union of integer triples required') from None
    if oset!=occupied or len(outline)!=len(occupied):raise RecipeError('outline: must equal the non-overlapping piece union')
    r['outline']=[list(c) for c in sorted(occupied)]
    m=r.get('manufacturing',{})
    if not isinstance(m,dict) or m.get('units')!='mm':raise RecipeError('manufacturing.units: expected mm')
    for field in ('pitch_mm','inset_mm'):
        if type(m.get(field)) not in (int,float) or not math.isfinite(m[field]):raise RecipeError(f'manufacturing.{field}: finite number required')
    if not 1<=m['pitch_mm']<=100:raise RecipeError('pitch_mm: supported range 1–100 mm')
    if not 0<=m['inset_mm']<m['pitch_mm']/4:raise RecipeError('inset_mm: require 0 <= inset < pitch/4')
    goals=r.get('goals',{})
    if not isinstance(goals,dict):raise RecipeError('goals: object required')
    r['goals']=goals;key=goals.get('first_key')
    if key is not None and (not isinstance(key,str) or key not in ids):raise RecipeError('goals.first_key: unknown piece')
    order=goals.get('removal_order',[])
    if not isinstance(order,list) or any(not isinstance(i,str) for i in order) or len(set(order))!=len(order) or any(i not in ids for i in order):raise RecipeError('goals.removal_order: unique known IDs required')
    if key is not None and order and key!=order[0]:raise RecipeError('first_key conflicts with removal_order[0]')
    for field in ('min_first_level','recursive_depth'):
        if type(goals.get(field,0)) is not int or goals.get(field,0)<0:raise RecipeError(f'goals.{field}: nonnegative integer required')
    if goals.get('recursive_depth',0)>len(ps)-2:raise RecipeError('recursive_depth: at least three remaining pieces are required')
    r['pieces']=sorted(ps,key=lambda p:p['id']);h=fingerprint(r)
    if check_fingerprint and r.get('fingerprint')!=h:raise RecipeError('fingerprint mismatch: changed outside editor; use import to revalidate')
    r['fingerprint']=h
    return r

def make_recipe(pieces,title='Untitled joinery',pitch_mm=12.0,inset_mm=.12,goals=None):
    r={'schema':1,'title':title,'pieces':[{'id':pid,'colour':COLOURS[i%len(COLOURS)],'cells':[list(c) for c in cs]} for i,(pid,cs) in enumerate(sorted(pieces.items()))],
       'outline':[list(c) for cs in pieces.values() for c in cs],'manufacturing':{'pitch_mm':pitch_mm,'inset_mm':inset_mm,'units':'mm','method':'whole-piece orthogonal erosion'},'goals':goals or {},'revision':1,'history':[]}
    return validate_recipe(r,False)

def load_recipe(path):
    try:return validate_recipe(json.loads(Path(path).read_text()))
    except (OSError,json.JSONDecodeError) as e:raise RecipeError(f'{path}: {e}') from e

def write_json(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=path.parent,prefix='.'+path.name,suffix='.tmp',delete=False) as f:
            tmp=Path(f.name);json.dump(data,f,ensure_ascii=False,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if tmp is not None and tmp.exists():tmp.unlink()

def revised(recipe,change,note):
    r=copy.deepcopy(recipe);change(r);r['outline']=[list(c) for p in r['pieces'] for c in p['cells']];r.pop('analysis',None)
    r['revision']=recipe.get('revision',1)+1;r.setdefault('history',[]).append({'parent':recipe['fingerprint'],'revision':r['revision'],'note':note})
    return validate_recipe(r,False)
