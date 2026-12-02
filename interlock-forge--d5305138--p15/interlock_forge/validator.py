"""Independent continuous swept-box verifier; no search collision imports."""
from itertools import combinations
from .model import validate_recipe

def _swept_collision(p,q,delta):
    lo=[min(p[k],p[k]+delta[k]) for k in range(3)]
    hi=[max(p[k]+1,p[k]+delta[k]+1) for k in range(3)]
    return all(max(lo[k],q[k])<min(hi[k],q[k]+1)-1e-10 for k in range(3))

def validate_trace(recipe,trace,allow_partial=False):
    errors=[];steps=0;pair_checks=0
    try:r=validate_recipe(recipe)
    except ValueError as e:return {'valid':False,'errors':[str(e)]}
    if not isinstance(trace,dict):return {'valid':False,'errors':['trace must be an object']}
    if trace.get('recipe_hash')!=r['fingerprint']:errors.append('stale trace: recipe fingerprint mismatch')
    pieces={p['id']:[tuple(c) for c in p['cells']] for p in r['pieces']};active=set(pieces);offsets={p:[0,0,0] for p in pieces};removed={};order=[]
    moves=trace.get('moves')
    if not isinstance(moves,list):return {'valid':False,'errors':['moves must be a list']}
    def sweep(group,axis,sign,count,phase):
        nonlocal steps,pair_checks
        delta=[0,0,0];delta[axis]=sign
        for sub in range(count):
            for pid in group:
                for cell in pieces[pid]:
                    p=[cell[k]+offsets[pid][k] for k in range(3)]
                    for other in active-set(group):
                        for oc in pieces[other]:
                            q=[oc[k]+offsets[other][k] for k in range(3)];pair_checks+=1
                            if _swept_collision(p,q,delta):errors.append(f'{phase}, substep {sub+1}: swept collision {pid}/{other} at {p} -> {q}');return False
            for pid in group:offsets[pid][axis]+=sign
            steps+=1
        return True
    def isolated_key(pid):
        ids=sorted(active);positions={p:[[c[k]+offsets[p][k] for k in range(3)] for c in pieces[p]] for p in ids}
        for size in range(1,len(ids)):
            for tup in combinations(ids,size):
                group=set(tup)
                if group=={pid} or group==active-{pid}:continue
                for axis in range(3):
                    for sign in (-1,1):
                        delta=[0,0,0];delta[axis]=sign
                        blocked=any(_swept_collision(a,b,delta) for m in group for s in active-group for a in positions[m] for b in positions[s])
                        if not blocked:return False
        return True
    for index,m in enumerate(moves):
        if not isinstance(m,dict):errors.append(f'move {index+1}: object required');break
        group=m.get('pieces',[]);kind=m.get('kind');axisname=m.get('axis');distance=m.get('distance')
        if not isinstance(group,list) or not group or any(not isinstance(p,str) for p in group) or len(set(group))!=len(group) or any(p not in active for p in group):errors.append(f'move {index+1}: unknown, duplicate or removed piece');break
        if axisname not in ('x','y','z') or type(distance) is not int or distance==0 or abs(distance)>10000:errors.append(f'move {index+1}: nonzero bounded integer axial distance required');break
        if kind not in ('prepare','remove') or kind=='remove' and len(group)!=1 or kind=='prepare' and len(group)==len(active):errors.append(f'move {index+1}: invalid group/removal semantics');break
        if len(order)<r['goals'].get('recursive_depth',0) and (kind=='prepare' or not isolated_key(group[0])):errors.append(f'move {index+1}: strict recursive prefix requires an isolated direct key');break
        axis='xyz'.index(axisname);sign=1 if distance>0 else -1
        if not sweep(group,axis,sign,abs(distance),f'move {index+1}'):break
        if kind=='remove':
            pid=group[0];others=active-{pid};required=r['goals'].get('removal_order',[]);stage=len(order)
            wanted=required[stage] if stage<len(required) else r['goals'].get('first_key') if stage==0 else None
            if wanted is not None and wanted!=pid:errors.append(f'move {index+1}: required key/order expects {wanted}, received {pid}');break
            pa=[c[axis]+offsets[pid][axis] for c in pieces[pid]];pb=[c[axis]+offsets[o][axis] for o in others for c in pieces[o]]
            if pb and not (min(pa)>=max(pb)+1 if sign>0 else max(pa)+1<=min(pb)):errors.append(f'move {index+1}: removal does not cross a separating plane');break
            removed[pid]=list(offsets[pid]);active.remove(pid);order.append(pid)
    if not errors and active and not allow_partial:errors.append(f'incomplete disassembly: active {sorted(active)}')
    reverse_ok=False
    if not errors:
        for rev,m in enumerate(reversed(moves)):
            group=m['pieces'];axis='xyz'.index(m['axis']);sign=-1 if m['distance']>0 else 1
            if m['kind']=='remove':active.add(group[0])
            if not sweep(group,axis,sign,abs(m['distance']),f'reassembly move {rev+1}'):break
        reverse_ok=not errors and active==set(pieces) and all(v==[0,0,0] for v in offsets.values())
        if not reverse_ok and not errors:errors.append('reassembly did not return exactly to original offsets')
    return {'valid':not errors,'errors':errors,'substeps_checked_including_reverse':steps,'box_pair_checks':pair_checks,'reassembly_exact':reverse_ok,'removed_count':len(removed),'removal_order':order,'recipe_hash':r['fingerprint'],'method':'continuous swept unit boxes per integer substep; strict overlap; removed pieces set aside until reverse replay'}
