"""Run from a pinned Outline Budget project directory."""
import csv,zipfile,io,itertools
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_erosion
from scipy.spatial import cKDTree
folder=Path('evidence')
rows=list(csv.DictReader((folder/'views.csv').open()))
meta=list(csv.DictReader((folder/'meshes.csv').open()))
assert len(rows)==3840 and len(meta)==128
families=['braid','flute','pod','ridge']
allrows={(r['mesh'],r['method'],int(r['pixels']),int(r['view'])):float(r['p95_px']) for r in rows}
means={(r['mesh'],r['method']):np.mean([allrows[(r['mesh'],r['method'],192,i)] for i in range(6,30)]) for r in meta}
scores={m:np.mean([means[(f+'-0',m)] for f in families]) for m in ['free','curvature','spread']}
winner=min(scores,key=scores.get)
a,b=[[np.array([means[(f+'-'+str(i),m)] for i in [1,2,3]]) for f in families] for m in ['silhouette',winner]]
# Enumerate ALL within-family 3-sample resamplings with multiplicity.
per=np.array(list(itertools.product(range(3),repeat=3)));ind=np.indices((27,27,27,27)).reshape(4,-1).T
aa=sum(np.sum(v[per],axis=1)[ind[:,i]] for i,v in enumerate(a))
bb=sum(np.sum(v[per],axis=1)[ind[:,i]] for i,v in enumerate(b))
print('independent winner',winner,'gain',1-np.mean(a)/np.mean(b),'exact',len(aa),'cluster-resample 95%',np.quantile(1-aa/bb,[.025,.975]))
assert all(int(r['target_faces'])==int(r['actual_faces']) and float(r['identity'])==0. for r in meta)
z=zipfile.ZipFile(folder/'geometry.zip')
def read(name):
 lines=z.read('braid-1/'+name+'.obj').decode().splitlines()
 return (np.array([l.split()[1:] for l in lines if l.startswith('v ')],float),np.array([l.split()[1:] for l in lines if l.startswith('f ')],int)-1)
src,fs=read('source');q,ft=read('silhouette')
angle=np.pi*(3-np.sqrt(5))*(13-6)+.41
zz=1-2*((13-6)+.5)/24
cam=np.array([np.sqrt(1-zz**2)*np.cos(angle),np.sqrt(1-zz**2)*np.sin(angle),zz])
right=np.cross([0,0,1],cam);right/=np.linalg.norm(right)
up=np.cross(cam,right);middle=.5*(src.min(0)+src.max(0));radius=np.max(np.linalg.norm(src-middle,axis=1))
def mask(p,faces,size=192):
 xy=((((p-middle)/radius)@np.stack([right,-up]).T)*.46+.5)*size*2
 out=np.zeros((size*2,size*2),bool)
 for tri in xy[faces]:
  lo=np.maximum(0,np.ceil(tri.min(0)-.5).astype(int));hi=np.minimum(size*2-1,np.floor(tri.max(0)-.5).astype(int))
  if np.any(hi<lo):continue
  xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
  signs=[]
  for i in range(3):
   v=tri[(i+1)%3]-tri[i];signs.append(v[0]*(yy-tri[i,1])-v[1]*(xx-tri[i,0]))
  inside=np.min(signs,axis=0)>=0;inside|=np.max(signs,axis=0)<=0
  out[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=inside
 out=out.reshape(size,2,size,2).sum((1,3))>=2
 return np.argwhere(out & ~binary_erosion(out))
source=mask(src,fs);output=mask(q,ft)
p95=np.percentile(np.r_[cKDTree(source).query(output)[0],cKDTree(output).query(source)[0]],95)
print('independent triangle half-plane mask and KDTree for occluded braid-1 cam13',p95,'released',allrows[('braid-1','silhouette',192,13)])
assert abs(p95-allrows[('braid-1','silhouette',192,13)])<1e-10

# Inspect held-view data for the rotation extension.  Each canonical view must
# agree with the V1 archive; all rotations share the exact same free comparator.
transfer_rows=list(csv.DictReader(Path("transfer-evidence/views.csv").open()))
assert len(transfer_rows)==864
for row in transfer_rows:
    mesh,vi=row["mesh"],int(row["held_view"])+6
    assert float(row["free_p95_px"])==allrows[(mesh,"free",192,vi)]
    if row["frame"]=="canonical":
        assert float(row["p95_px"])==allrows[(mesh,"silhouette",192,vi)]
r=list(csv.DictReader(Path("transfer-evidence/meshes.csv").open()))
for frame in ["canonical","tilt31","tilt67"]:
    kept=[row for row in r if row["frame"]==frame]
    ref={row["mesh"]:set(row["locks"].split()) for row in r if row["frame"]=="canonical"}
    overlap=[]
    for row in kept:
        locks=set(row["locks"].split());base=ref[row["mesh"]]
        overlap.append(len(locks&base)/len(locks|base))
        assert overlap[-1]==float(row["lock_jaccard"])
    print("rotation",frame,"mean overlap",np.mean(overlap),"worse than free",
          sum(float(row["held_px"])>float(row["free_held_px"]) for row in kept))

# Independently reconstruct training frames using Rodrigues' formula, and
# verify the archived minimum angular separation from all fixed held views.
import json
cams=json.loads(Path("transfer-evidence/cameras.json").read_text())
held=np.array(cams["evaluation"])
base=np.array(cams["training"]["canonical"]["visible"])
for name,axis,angle in [("canonical",[0,0,1],0),("tilt31",[1,2,3],31),("tilt67",[2,-1,3],67)]:
    n=np.array(axis,dtype=float);n/=np.linalg.norm(n)
    a=np.radians(angle)
    vertices=base*np.cos(a)+np.cross(n,base)*np.sin(a)+(base@n)[:,None]*n*(1-np.cos(a))
    np.testing.assert_allclose(vertices,cams["training"][name]["visible"],atol=1e-15)
    separation=np.degrees(np.arccos(np.max(vertices@held.T)))
    assert abs(separation-cams["training"][name]["min_separation_degrees"])<1e-10
    print("rotation minimum evaluation separation",name,separation)
