"""Run after the fresh bench, standalone braid-1 and transfer commands."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.spatial import cKDTree

def read(path):
    with Path(path).open() as stream:
        return list(csv.DictReader(stream))

for name in ("result.json", "cameras.json", "meshes.csv", "views.csv", "rotated-models.zip"):
    assert (Path("rerun-transfer")/name).read_bytes() == (Path("transfer-evidence")/name).read_bytes()
assert Path("rerun/geometry.zip").read_bytes() == Path("evidence/geometry.zip").read_bytes()
single=read("rerun-single/meshes.csv")
assert single==[r for r in read("rerun/meshes.csv") if r["mesh"]=="braid-1"]
meshes=read("rerun-transfer/meshes.csv")
views=read("rerun-transfer/views.csv")
assert len(meshes)==36 and len(views)==864
for frame in ("canonical","tilt31","tilt67"):
    dataset=[r for r in meshes if r["frame"]==frame]
    scores=[r for r in views if r["frame"]==frame]
    overlaps=[]
    for r in dataset:
        original=next(o for o in meshes if o["mesh"]==r["mesh"] and o["frame"]=="canonical")
        a,b=[set(x["locks"].split()) for x in (r,original)]
        overlaps.append(len(a & b)/len(a | b))
        assert int(r["reverse_order_same"])==1
    gain=1-sum(float(r["p95_px"]) for r in scores)/sum(float(r["free_p95_px"]) for r in scores)
    print(frame, gain, "mean lock Jaccard", np.mean(overlaps))
def obj(z,name):
 data=z.read(name).decode().splitlines()
 return np.array([l.split()[1:] for l in data if l.startswith('v ')],float),np.array([l.split()[1:] for l in data if l.startswith('f ')],int)-1
def mask(p,f,center,radius,cam,n):
 ref=np.eye(3)[1 if abs(cam[2])>=.9 else 2]
 right=np.cross(ref,cam);right/=np.linalg.norm(right);up=np.cross(cam,right)
 pts=((p-center)/radius)@np.array([right,-up]).T
 pts=(.5+.46*pts)*(2*n)
 occupied=np.zeros((2*n,2*n),np.uint8)
 for tri in pts[f]:
  for iy in range(max(0,int(np.ceil(min(tri[:,1])-.5))),min(2*n-1,int(np.floor(max(tri[:,1])-.5)))+1):
   y=iy+.5
   cuts=[]
   for u,v in zip(tri,np.roll(tri,-1,axis=0)):
    if min(u[1],v[1])<=y<max(u[1],v[1]):
     cuts.append(u[0]+(y-u[1])/(v[1]-u[1])*(v[0]-u[0]))
   if len(cuts)==2: occupied[iy,max(0,int(np.ceil(min(cuts)-.5))):min(2*n,int(np.floor(max(cuts)-.5))+1)]=1
 solid=(occupied[::2,::2]+occupied[::2,1::2]+occupied[1::2,::2]+occupied[1::2,1::2])>=2
 inside=solid.copy()
 for axis in (0,1):
  for shift in (-1,1): inside &= np.roll(solid,shift,axis=axis)
 return np.array(np.where(solid & ~inside)).T
def distance(a,b):
 return np.quantile(np.r_[cKDTree(a).query(b)[0],cKDTree(b).query(a)[0]],.95)

cams=np.array(json.loads(Path("rerun-transfer/cameras.json").read_text())["evaluation"])
with ZipFile("rerun/geometry.zip") as src, ZipFile("rerun-transfer/rotated-models.zip") as models:
    for mesh,frame,view in [("flute-3","tilt31",21),("flute-2","tilt67",0)]:
        p,f=obj(src,mesh+"/source.obj")
        q,g=obj(models,mesh+"/"+frame+".obj")
        b,h=obj(src,mesh+"/free.obj")
        center=.5*(p.min(0)+p.max(0)); radius=np.linalg.norm(p-center,axis=1).max()
        reference=mask(p,f,center,radius,cams[view],192)
        changed=distance(reference,mask(q,g,center,radius,cams[view],192))
        baseline=distance(reference,mask(b,h,center,radius,cams[view],192))
        row=next(r for r in views if r["mesh"]==mesh and r["frame"]==frame and int(r["held_view"])==view)
        assert changed==float(row["p95_px"]) and baseline==float(row["free_p95_px"])
        print(mesh,frame,view,"rotated vs free",changed,baseline)
