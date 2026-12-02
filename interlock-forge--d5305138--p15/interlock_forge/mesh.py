"""Whole-piece orthogonal erosion and separate triangle-topology audit."""
from collections import defaultdict
from itertools import product
import math
from pathlib import Path
import struct

def piece_mesh(cells,pitch,inset):
    cells=set(map(tuple,cells))
    if not cells or not 0<=inset<pitch/4:raise ValueError('invalid cells or inset')
    axes=[]
    for a in range(3):
        low=min(c[a] for c in cells);high=max(c[a] for c in cells)+1;lo=low*pitch+inset;hi=high*pitch-inset
        axes.append(sorted({round(x,9) for k in range(low,high+1) for x in (k*pitch-inset,k*pitch+inset) if lo-1e-8<=x<=hi+1e-8}))
    if math.prod(len(a)-1 for a in axes)>2_000_000:raise ValueError('manufacturing grid exceeds 2,000,000 cells')
    cover=[]
    for a in range(3):
        ca=[]
        for l,h in zip(axes[a],axes[a][1:]):
            m=(l+h)/2;ca.append(range(math.floor((m-inset+1e-7)/pitch),math.floor((m+inset-1e-7)/pitch)+1))
        cover.append(ca)
    inside={ix for ix in product(*(range(len(a)-1) for a in axes)) if all(v in cells for v in product(*(cover[a][ix[a]] for a in range(3))))}
    quads=[((-1,0,0),((0,0,0),(0,0,1),(0,1,1),(0,1,0))),((1,0,0),((1,0,0),(1,1,0),(1,1,1),(1,0,1))),
           ((0,-1,0),((0,0,0),(1,0,0),(1,0,1),(0,0,1))),((0,1,0),((0,1,0),(0,1,1),(1,1,1),(1,1,0))),
           ((0,0,-1),((0,0,0),(0,1,0),(1,1,0),(1,0,0))),((0,0,1),((0,0,1),(1,0,1),(1,1,1),(0,1,1)))]
    vertices=[];faces=[];lookup={}
    for ix in sorted(inside):
        for delta,corners in quads:
            if tuple(ix[a]+delta[a] for a in range(3)) in inside:continue
            ids=[]
            for corner in corners:
                v=tuple(axes[a][ix[a]+corner[a]] for a in range(3))
                if v not in lookup:lookup[v]=len(vertices);vertices.append(v)
                ids.append(lookup[v])
            faces.extend(((ids[0],ids[1],ids[2]),(ids[0],ids[2],ids[3])))
    return vertices,faces

def _cross(a,b):return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
def _sub(a,b):return tuple(a[k]-b[k] for k in range(3))

def audit_mesh(vertices,faces):
    points=[];weld={};mapping={}
    for i,v in enumerate(vertices):
        q=tuple(round(float(x),6) for x in v)
        if q not in weld:weld[q]=len(points);points.append(q)
        mapping[i]=weld[q]
    tris=[tuple(mapping[i] for i in f) for f in faces];edges=defaultdict(list);links=defaultdict(list);degenerate=0;volume=0.
    for fi,f in enumerate(tris):
        a,b,c=[points[i] for i in f];area=_cross(_sub(b,a),_sub(c,a))
        if sum(x*x for x in area)<1e-16:degenerate+=1
        bc=_cross(b,c);volume+=sum(a[k]*bc[k] for k in range(3))/6
        for j in range(3):
            u,v=f[j],f[(j+1)%3];edges[tuple(sorted((u,v)))].append((fi,1 if u<v else -1));links[f[j]].append((f[(j+1)%3],f[(j+2)%3]))
    neighbours=[set() for _ in tris]
    for es in edges.values():
        for f1,_ in es:neighbours[f1].update(f2 for f2,_ in es if f2!=f1)
    seen=set();components=0
    for fi in range(len(tris)):
        if fi in seen:continue
        components+=1;stack=[fi];seen.add(fi)
        while stack:
            for j in neighbours[stack.pop()]:
                if j not in seen:seen.add(j);stack.append(j)
    nonmanifold=0
    for v,ls in links.items():
        graph=defaultdict(list)
        for a,b in ls:graph[a].append(b);graph[b].append(a)
        visited=set();todo=[next(iter(graph))]
        while todo:
            x=todo.pop()
            if x not in visited:visited.add(x);todo.extend(graph[x])
        if len(visited)!=len(graph) or any(len(n)!=2 for n in graph.values()):nonmanifold+=1
    badedges=sum(len(es)!=2 for es in edges.values());badwinding=sum(len(es)==2 and sum(sign for f,sign in es)!=0 for es in edges.values())
    bounds=[[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]] if points else []
    return {'watertight':bool(tris) and badedges==0 and badwinding==0 and degenerate==0 and nonmanifold==0,'surface_components':components,'bad_edges':badedges,'bad_winding_edges':badwinding,'nonmanifold_vertices':nonmanifold,'degenerate_triangles':degenerate,'vertices':len(points),'triangles':len(tris),'volume_mm3':round(volume,6),'bounds_mm':bounds,'euler_characteristic':len(points)-len(edges)+len(tris)}

def write_stl(path,vertices,faces,label='Interlock Forge'):
    with open(path,'wb') as f:
        f.write(label.encode('ascii','replace')[:80].ljust(80,b' '));f.write(struct.pack('<I',len(faces)))
        for tri in faces:
            a,b,c=[vertices[i] for i in tri];normal=_cross(_sub(b,a),_sub(c,a));length=math.sqrt(sum(x*x for x in normal));normal=tuple(x/length for x in normal)
            f.write(struct.pack('<12fH',*normal,*a,*b,*c,0))

def read_stl(path):
    data=Path(path).read_bytes()
    if len(data)<84:raise ValueError('binary STL too short')
    count=struct.unpack_from('<I',data,80)[0]
    if len(data)!=84+50*count:raise ValueError('binary STL length mismatch')
    vertices=[];faces=[]
    for i in range(count):
        v=struct.unpack_from('<12fH',data,84+50*i);faces.append((len(vertices),len(vertices)+1,len(vertices)+2));vertices.extend(tuple(v[j:j+3]) for j in (3,6,9))
    return vertices,faces

def write_scad(path,vertices,faces,label,pitch,inset):
    import json
    with open(path,'w') as f:
        f.write(f'// {label}; millimetres; nominal pitch {pitch}; boundary inset {inset}; mating gap {2*inset}\n// Whole-piece orthogonal erosion; digital verification only.\n')
        f.write('polyhedron(points='+json.dumps(vertices,separators=(',',':'))+',faces='+json.dumps([list(reversed(t)) for t in faces],separators=(',',':'))+',convexity=20);\n')
