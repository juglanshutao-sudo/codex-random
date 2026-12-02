#!/usr/bin/env python3
"""Crease Census — local conditions for explicitly active interior creases."""
import argparse
import copy
import json
import math
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path


class InputError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise InputError(message)


def number(x):
    return type(x) in (float, int) and abs(x) <= 1e12 and math.isfinite(x)


def vertex(index, edges, sectors, tol):
    n = len(edges)
    a, b = math.fsum(sectors[::2]), math.fsum(sectors[1::2])
    failures = []
    if n < 2 or n % 2:
        failures.append(f"active degree {n} must be even and at least two")
    if n % 2 == 0 and abs(a-b) > tol:
        failures.append(f"alternating sums differ by {abs(a-b):.8g}° (limit {tol:g}°)")
    minima = []
    for i, angle in enumerate(sectors):
        if angle + tol < min(sectors[i-1], sectors[(i+1) % n]):
            minima.append([edges[i], edges[(i+1) % n]])
    return dict(vertex=index, edges_ccw=edges, sectors_deg=sectors, alternating_sums_deg=[a,b],
                alternating_difference_deg=a-b, opposite_pairs=minima, failures=failures)


def labels(raw, n, allowed):
    require(isinstance(raw, list) and len(raw) == n, 'one assignment required per edge')
    require(all(isinstance(s,str) and len(s)==1 and s in allowed for s in raw),
            f'supported assignments: {", ".join(allowed)}')
    return list(raw)


def cross(p, q, r):
    return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])


def topology(coords, edge_list, signs):
    # Exact predicates on decimal spellings of the imported Python numbers.
    points = [tuple(Fraction(str(x)) for x in p) for p in coords]
    boxes = [(min(points[u][0],points[v][0]),max(points[u][0],points[v][0]),
              min(points[u][1],points[v][1]),max(points[u][1],points[v][1])) for u,v in edge_list]
    for i,(u,v) in enumerate(edge_list):
        p,q = points[u],points[v]
        x,X,y,Y = boxes[i]
        for j in range(i):
            a,A,b,B = boxes[j]
            if X<a or A<x or Y<b or B<y:
                continue
            w,z = edge_list[j]
            r,s = points[w],points[z]
            common = {u,v} & {w,z}
            if common:
                # Collinear rays directed to opposite sides meet at only their shared vertex.
                if cross(p,q,r) or cross(p,q,s):
                    continue
                k = common.pop()
                t = points[u if k==v else v]
                o = points[w if k==z else z]
                c = points[k]
                if (t[0]-c[0])*(o[0]-c[0])+(t[1]-c[1])*(o[1]-c[1]) < 0:
                    continue
                raise InputError(f'edges {j},{i} overlap along a coincident ray')
            if cross(p,q,r)*cross(p,q,s)<=0 and cross(r,s,p)*cross(r,s,q)<=0:
                raise InputError(f'edges {j},{i} intersect without a shared vertex; split them first')
    border = [pair for pair,sign in zip(edge_list,signs) if sign=='B']
    counts = Counter(i for pair in border for i in pair)
    require(border and all(n==2 for n in counts.values()), 'B edges must form closed disjoint boundary loops')
    for i,((u,v),sign) in enumerate(zip(edge_list,signs)):
        if sign=='B':
            continue
        x,y = [(a+b)/2 for a,b in zip(points[u],points[v])]
        crossings = 0
        for w,z in border:
            (ax,ay),(bx,by) = points[w],points[z]
            if (ay>y)!=(by>y) and x < ax+(bx-ax)*(y-ay)/(by-ay):
                crossings += 1
        require(crossings%2, f'edge {i} falls outside paper boundary')
    return set(counts)


def parse(doc,tol):
    require(isinstance(doc,dict),'expected a JSON object')
    if 'sectors_deg' in doc:
        require('edges_vertices' not in doc and 'vertices_coords' not in doc,'choose either sectors or FOLD topology')
        sectors = doc['sectors_deg']
        require(isinstance(sectors,list) and 2<=len(sectors)<=128 and
                all(number(s) and 0<s<360 for s in sectors),'expected 2–128 positive finite sectors below 360°')
        require(abs(math.fsum(sectors)-360)<=1e-8,'sector angles must sum to 360° within 1e-8°')
        signs = labels(doc.get('assignments',['U']*len(sectors)),len(sectors),'MVU')
        return signs, [vertex(0,list(range(len(sectors))),sectors,tol)], [], 'sector'
    require(not doc.get('file_frames') and 'frame_parent' not in doc,'select a standalone frame before import')
    classes = doc.get('frame_classes',[])
    require(isinstance(classes,list) and 'foldedForm' not in classes,'expected unfolded planar coordinates')
    coords, edges = doc.get('vertices_coords'), doc.get('edges_vertices')
    require(isinstance(coords,list) and 3<=len(coords)<=512,'expected 3–512 2D vertices')
    require(all(isinstance(p,list) and len(p)==2 and all(number(x) for x in p) for p in coords),
            'coordinates must be finite 2D numbers of magnitude at most 1e12')
    require(len({tuple(p) for p in coords})==len(coords),'duplicate vertex coordinates')
    require(isinstance(edges,list) and 3<=len(edges)<=512,'expected 3–512 edges')
    require(all(isinstance(e,list) and len(e)==2 and all(type(i)==int and 0<=i<len(coords) for i in e)
                and e[0]!=e[1] for e in edges),'invalid edge endpoint or self-loop')
    require(len({tuple(sorted(e)) for e in edges})==len(edges),'duplicate undirected edge')
    signs=labels(doc.get('edges_assignment'),len(edges),'BMVU')
    boundary=topology(coords,edges,signs)
    incident=[[] for _ in coords]
    for e,(u,v) in enumerate(edges):
        for origin,other in [(u,v),(v,u)]:
            x,y=coords[origin]
            a,b=coords[other]
            incident[origin].append((math.degrees(math.atan2(b-y,a-x))%360,e))
    vertices=[]
    for i,rays in enumerate(incident):
        require(rays,f'unused vertex {i}')
        if i in boundary:
            continue
        rays.sort()
        sectors=[(rays[(k+1)%len(rays)][0]-ang)%360 for k,(ang,e) in enumerate(rays)]
        if len(rays)==1:
            sectors=[360]
        require(all(s>0 for s in sectors),f'vertex {i} has numerically indistinguishable rays')
        vertices.append(vertex(i,[e for _,e in rays],sectors,tol))
    return signs,vertices,sorted(boundary),'FOLD'


def propagate(state, vertices, trail):
    while True:
        changed=False
        for v in vertices:
            idx=v['vertex']
            for a,b in v['opposite_pairs']:
                if state[a]==state[b]!='U':
                    return f'vertex {idx}: strict minimum requires opposite edges {a},{b}; both {state[a]}'
                if (state[a]=='U') != (state[b]=='U'):
                    known,unknown=(b,a) if state[a]=='U' else (a,b)
                    state[unknown]='V' if state[known]=='M' else 'M'
                    trail.append(dict(edge=unknown, value=state[unknown], vertex=idx, rule='strict minimum', partner=known))
                    changed=True
            edges=v['edges_ccw']
            unknown=[e for e in edges if state[e]=='U']
            m=sum(state[e]=='M' for e in edges)
            n=len(edges)
            targets=[t for t in (n//2-1,n//2+1) if m<=t<=m+len(unknown)]
            if not targets:
                return f'vertex {idx}: Maekawa impossible on edges {edges}, M={m}, U={len(unknown)}, degree={n}'
            if unknown and (max(targets)==m or min(targets)==m+len(unknown)):
                for e in unknown:
                    state[e]='V' if max(targets)==m else 'M'
                    trail.append(dict(edge=e, value=state[e], vertex=idx, rule='Maekawa', feasible_mountain_totals=targets))
                changed=True
        if not changed:
            return None


def analyze(doc,tol=1e-6,cap=16,budget=50000):
    require(number(tol) and 0<=tol<=1,'tolerance must be 0–1 degree')
    require(type(cap)==int and 1<=cap<=1024,'cap must be 1–1024')
    require(type(budget)==int and 1<=budget<=1000000,'node budget must be 1–1000000')
    signs,vertices,boundary,mode=parse(doc,tol)
    active=sorted({e for v in vertices for e in v['edges_ccw']})
    report=dict(mode=mode, tolerance_deg=tol, boundary_vertices=boundary, vertices=vertices, active_edges=active,
                unconstrained_unknown_edges=[e for e,s in enumerate(signs) if s=='U' and e not in active],
                candidates=[], nodes=0, complete=True, stop='exhausted', first_rejection=None)
    if any(v['failures'] for v in vertices):
        report['status']='contradiction'
        report['stop']='geometry'
        return report
    if not vertices:
        report.update(status='no-interior-vertices',stop='no applicable constraints')
        return report
    degree=Counter(e for v in vertices for e in v['edges_ccw'])
    order=sorted(active,key=lambda e:(-degree[e],e))
    stack=[signs]
    while stack:
        if report['nodes']>=budget:
            report.update(complete=False,stop='node budget')
            break
        state=stack.pop()
        report['nodes']+=1
        assumptions=''.join(state)
        trail=[]
        conflict=propagate(state,vertices,trail)
        if conflict:
            if report['first_rejection'] is None:
                report['first_rejection']=dict(before_propagation=assumptions,after_propagation=''.join(state),reason=conflict, deductions=trail)
            continue
        edge=next((e for e in order if state[e]=='U'),None)
        if edge is None:
            report['candidates'].append(''.join(state))
            if len(report['candidates'])==cap and stack:
                report.update(complete=False,stop='candidate cap')
                break
        else:
            for sign in 'VM':
                child=state.copy()
                child[edge]=sign
                stack.append(child)
    report['status']=('candidates' if report['candidates'] else
                      'contradiction' if report['complete'] else 'undetermined')
    return report


def summary(r):
    lines=[f"CREASE CENSUS  |  {r['status']}  |  {r['mode']}",'']
    for v in r['vertices']:
        lines.extend([f"v{v['vertex']}  CCW edges {v['edges_ccw']}",
                      '  CCW sectors (deg)  '+' / '.join(f'{s:.6g}' for s in v['sectors_deg']),
                      f"  alternating sums {v['alternating_sums_deg']}   difference {v['alternating_difference_deg']:.8g}°",
                      f"  strict-minimum opposite pairs {v['opposite_pairs']}"])
        lines.extend('  FAIL  '+f for f in v['failures'])
    if r['first_rejection']:
        rejection=r['first_rejection']
        for step in rejection['deductions']:
            lines.append(f"  v{step['vertex']} forces edge {step['edge']}={step['value']} by {step['rule']}")
        lines.append('Rejected branch: '+rejection['reason'])
    lines.extend([f"Boundary vertices skipped: {r['boundary_vertices']}",
                  f"Unknown edges outside interior constraints: {r['unconstrained_unknown_edges']}",
                  f"{len(r['candidates'])} candidate(s); {r['nodes']} nodes; {r['stop']}; complete={r['complete']}"])
    lines.extend(f"  [{i}] {s}" for i,s in enumerate(r['candidates']))
    lines.append('Each candidate satisfies the selected local tests only. Sheet-wide layer order is untested.')
    return '\n'.join(lines)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',help='standalone planar FOLD or sector JSON; - for stdin')
    parser.add_argument('--tol',type=float,default=1e-6,help='alternating-difference / strict-minimum tolerance in degrees')
    parser.add_argument('--cap',type=int,default=16,help='maximum candidates (default 16)')
    parser.add_argument('--nodes',type=int,default=50000,help='node budget (default 50000)')
    parser.add_argument('--json',action='store_true',help='machine-readable full report')
    parser.add_argument('--export',type=Path,help='create a new input-format file from a candidate')
    parser.add_argument('--index',type=int,default=0,help='zero-based candidate index for --export')
    args=parser.parse_args(argv)
    try:
        raw=sys.stdin.buffer.read(2_000_001) if args.input=='-' else read_limited(args.input)
        require(len(raw)<=2_000_000,'input exceeds 2 MB')
        doc=json.loads(raw)
        r=analyze(doc,args.tol,args.cap,args.nodes)
        if args.export:
            require(0<=args.index<len(r['candidates']),'candidate index unavailable in this report')
            output=copy.deepcopy(doc)
            field='edges_assignment' if r['mode']=='FOLD' else 'assignments'
            output[field]=list(r['candidates'][args.index])
            if r['mode']=='FOLD':
                # A legacy angle field may be inconsistent after unknown labels are assigned.
                for key in ('edges_foldAngle','edges_foldAngles'):
                    output.pop(key,None)
            payload=json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
            with args.export.open('x',encoding='utf-8') as f:
                f.write(payload)
        print(json.dumps(r,indent=2,allow_nan=False) if args.json else summary(r))
        return 0
    except (ValueError,OSError,RecursionError) as exc:
        print(f'crease-census: {exc}',file=sys.stderr)
        return 2


def read_limited(path):
    with open(path,'rb') as f:
        return f.read(2_000_001)


if __name__=='__main__':
    sys.exit(main())
