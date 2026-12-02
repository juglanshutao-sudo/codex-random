"""Reproducible orthographic outline experiment. Uses an ephemeral C++17 build."""
import argparse
import csv
import ctypes
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
from numpy.ctypeslib import ndpointer
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion, distance_transform_edt
from scipy.spatial.transform import Rotation

FAMILIES = ("braid", "flute", "pod", "ridge")
METHODS = ("free", "curvature", "spread", "silhouette")
SIDE = 192
SAMPLES = 4096
SEED = 20261201


class Kernel:
    def __init__(self, build_dir):
        libpath = Path(build_dir) / "geom.so"
        subprocess.run(["c++", "-std=c++17", "-O2", "-shared", "-fPIC",
                        str(Path(__file__).with_name("geom.cpp")), "-o", str(libpath)], check=True)
        self.lib = ctypes.CDLL(str(libpath))
        real = ndpointer(np.float64, flags="C_CONTIGUOUS")
        ints = ndpointer(np.int32, flags="C_CONTIGUOUS")
        byte = ndpointer(np.uint8, flags="C_CONTIGUOUS")
        count = ctypes.c_int
        self.lib.raster.argtypes = [real, ints, count, count, ints]
        self.lib.raster.restype = None
        self.lib.reduce_mesh.argtypes = [real, count, ints, count, byte, count, ints]
        self.lib.reduce_mesh.restype = count
        self.lib.surface.argtypes = [real, ints, count, real, count, real]
        self.lib.surface.restype = None


def generated(family, variant):
    """A 2:3 tube knot, fluted spindle vessel, warped seed pod and ridged torus."""
    nu, nv = 36, 16
    u = np.arange(nu)[:, None] * 2 * np.pi / nu
    ring = family in ("braid", "ridge")
    v = (np.arange(nv)[None, :] * 2 * np.pi / nv if ring
         else np.arange(1, nv)[None, :] * np.pi / nv)
    phase = 0.29 * variant
    if family == "braid":
        def center(t):
            r = 1.05 + (.29 + .022 * variant) * np.cos(3 * t + phase)
            return np.stack((r * np.cos(2*t), r * np.sin(2*t), .56*np.sin(3*t+phase)), axis=-1)
        centerline = center(u)
        tangent = center(u + 1e-5) - center(u - 1e-5)
        tangent /= np.linalg.norm(tangent, axis=-1, keepdims=True)
        normal = np.cross(tangent, [0., 0., 1.])
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        radii = .14 + .02 * np.cos(5*u + phase)
        p = centerline + radii[..., None] * (np.cos(v)[..., None]*normal +
                                            np.sin(v)[..., None]*np.cross(tangent, normal))
    else:
        if family == "ridge":
            minor = .28 + .055*np.cos((4+variant)*u + 2*v)
            r = 1.03 + minor*np.cos(v)
            z = .88*minor*np.sin(v) + .15*np.sin(3*u+phase)
        elif family == "flute":
            r = np.sin(v)*(.73 + .22*np.cos(3*v+phase))*(1+.14*np.cos((6+variant)*u+.7*v))
            z = 1.22*np.cos(v) + 0*u
        else:
            r = np.sin(v)*(.9+.18*np.cos(v))*(1+.19*np.sin((3+variant)*u+2*v)*np.sin(v))
            z = 1.18*np.cos(v) + .14*np.sin(2*u+phase)*np.sin(v)**2
        p = np.stack((r*np.cos(u), r*np.sin(u), z), axis=-1)
    width = p.shape[1]
    points = p.reshape(-1, 3).tolist()
    faces = []
    if not ring:
        top, bottom = len(points), len(points)+1
        z = 1.22 if family == "flute" else 1.18
        points.extend([[0, 0, z], [0, 0, -z]])
    for i in range(nu):
        h = (i+1) % nu
        for j in range(width if ring else width-1):
            k = (j+1) % width
            a,b,c,d = i*width+j,h*width+j,h*width+k,i*width+k
            if (i+j) % 2:
                faces.extend(((a,b,d),(b,c,d)))
            else:
                faces.extend(((a,b,c),(a,c,d)))
        if not ring:
            faces.extend(((top,h*width,i*width), (bottom,(i+1)*width-1,(h+1)*width-1)))
    rng = np.random.default_rng(SEED+100*FAMILIES.index(family)+variant)
    points = Rotation.random(random_state=rng).apply(points)
    return np.ascontiguousarray(points), np.array(faces,np.int32)


def write_obj(path, p, f):
    with path.open("w", encoding="utf8") as stream:
        stream.write("# Outline Budget | indexed triangle mesh\n")
        np.savetxt(stream, p, fmt="v %.17g %.17g %.17g")
        np.savetxt(stream, f+1, fmt="f %d %d %d")


def read_obj(path):
    p, f = [], []
    for number, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
        fields = line.partition("#")[0].split()
        if not fields:
            continue
        try:
            if fields[0] == "v":
                if len(fields)!=4:
                    raise ValueError("expected three vertex coordinates")
                p.append([float(v) for v in fields[1:]])
            elif fields[0] == "f":
                if len(fields)!=4:
                    raise ValueError("only triangular faces accepted")
                idx = [int(v.split("/")[0]) for v in fields[1:]]
                if any(i == 0 or i > len(p) or i < -len(p) for i in idx):
                    raise ValueError("vertex index out of range")
                f.append([i-1 if i>0 else len(p)+i for i in idx])
            elif fields[0] not in ("vn","vt","g","o","s","mtllib","usemtl"):
                raise ValueError("unsupported OBJ directive "+fields[0])
        except ValueError as err:
            raise ValueError(f"OBJ line {number}: {err}") from err
    return np.asarray(p,np.float64), np.asarray(f,np.int32)


def topology(p, f):
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<4 or not np.isfinite(p).all():
        raise ValueError("expected finite 3D vertices")
    if f.ndim!=2 or f.shape[1]!=3 or len(f)<4 or f.min()<0 or f.max()>=len(p):
        raise ValueError("invalid face indices or missing triangular faces")
    if len(np.unique(f))!=len(p):
        raise ValueError("isolated vertices")
    if len(np.unique(np.sort(f,axis=1),axis=0))!=len(f):
        raise ValueError("duplicate faces")
    tri = p[f]
    if np.any(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)<1e-13):
        raise ValueError("degenerate face")
    edges = np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
    distinct, counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    if len(np.unique(edges,axis=0))!=len(edges) or np.any(counts!=2):
        raise ValueError("requires consistently wound closed manifold edges")
    # The link of each vertex must be one cycle, including across disconnected shells.
    links = [{} for _ in p]
    for a,b,c in f.tolist():
        links[a][b]=c
        links[b][c]=a
        links[c][a]=b
    for graph in links:
        start=next(iter(graph)); seen=set(); pos=start
        while pos not in seen:
            seen.add(pos); pos=graph[pos]
        if pos!=start or len(seen)!=len(graph):
            raise ValueError("non-manifold vertex link")
    return len(p)-len(distinct)+len(f)


def frame(p):
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<4 or not np.isfinite(p).all():
        raise ValueError("expected finite 3D vertices")
    low, high = p.min(axis=0), p.max(axis=0)
    middle = .5*low+.5*high
    radius = np.linalg.norm(p-middle,axis=1).max()
    if radius<=0 or not np.isfinite(radius):
        raise ValueError("mesh extent must be finite and positive")
    return np.ascontiguousarray((p-middle)/radius)


def generated_case(family,variant):
    # Preserve V1 batch seeds when replaying an isolated generated model.
    seed=SEED+4*FAMILIES.index(family)+variant
    return (f"{family}-{variant}",*generated(family,variant),seed)


def cameras():
    visible = [s*v for v in np.eye(3) for s in (1,-1)]
    hidden = []
    for i in range(24):
        z = 1-2*(i+.5)/24
        a = (math.pi*(3-math.sqrt(5)))*i+.41
        r = math.sqrt(1-z*z)
        hidden.append(np.array([r*math.cos(a),r*math.sin(a),z]))
    return visible+hidden


def render(k, p, f, camera, side, need_votes=False):
    ref = (0,0,1) if abs(camera[2])<.9 else (0,1,0)
    right = np.cross(ref,camera); right /= np.linalg.norm(right)
    up = np.cross(camera,right)
    high = 2*side
    coordinates = np.ascontiguousarray(p@np.stack([right,-up,camera]).T)
    coordinates[:,:2] = (coordinates[:,:2]*.46+.5)*high
    owner = np.empty((high,high),np.int32)
    k.lib.raster(coordinates,f,len(f),high,owner)
    mask = ((owner>=0).reshape(side,2,side,2).sum(axis=(1,3))>=2)
    if not need_votes:
        return mask
    # Vote on true high-resolution border samples before four-sample reduction.
    solid = owner>=0
    yy,xx = np.nonzero(solid & ~binary_erosion(solid))
    face = f[owner[yy,xx]]
    d = coordinates[face,:2]-np.stack((xx+.5,yy+.5),axis=1)[:,None,:]
    ids = face[np.arange(len(yy)),np.argmin(np.sum(d*d,axis=2),axis=1)]
    return mask,np.bincount(ids,minlength=len(p))


def locksets(p,f,votes,rate):
    n = max(1,round(len(p)*rate)) if rate else 0
    indices = np.arange(len(p))
    tri = p[f]
    norm = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    norm /= np.linalg.norm(norm,axis=1)[:,None]
    average = np.zeros_like(p)
    for i in range(3):
        np.add.at(average,f[:,i],norm)
    average /= np.maximum(np.linalg.norm(average,axis=1)[:,None],1e-15)
    curvature = np.zeros(len(p))
    for j in range(3):
        np.maximum.at(curvature,f[:,j],1-np.einsum("ij,ij->i",average[f[:,j]],norm))
    spread = []
    if n:
        index = int(np.argmax(np.sum((p-p.mean(axis=0))**2,axis=1)))
        distances = np.full(len(p),np.inf)
        for _ in range(n):
            spread.append(index)
            distances = np.minimum(distances,np.sum((p-p[index])**2,axis=1))
            distances[spread] = -1
            index = int(np.argmax(distances))
    votes = np.asarray(votes)
    return {"free": [], "curvature": np.lexsort((indices,-curvature))[:n].tolist(),
            "spread": spread, "silhouette": np.lexsort((indices,-votes.sum(axis=0),
                                         -(votes>0).sum(axis=0)))[:n].tolist()}


def reduced(k,p,f,locks,target):
    mask=np.zeros(len(p),np.uint8); mask[locks]=1
    out=np.empty_like(f)
    n=k.lib.reduce_mesh(p,len(p),f,len(f),mask,target,out)
    if n!=target:
        raise ValueError(f"unreachable target {target}, simplifier stopped at {n}")
    used,compact = np.unique(out[:n].ravel(),return_inverse=True)
    if not set(locks).issubset(used.tolist()):
        raise RuntimeError("lost a locked vertex")
    return used,compact.reshape(-1,3).astype(np.int32)


def boundary(mask):
    contour = mask & ~binary_erosion(mask)
    if not contour.any():
        raise ValueError("empty raster silhouette; increase the image size")
    return contour, distance_transform_edt(~contour)


def contour_error(a,b):
    aa,da = a; bb,db = b
    return float(np.percentile(np.r_[da[bb],db[aa]],95))


def sample_surface(p,f,seed):
    rng = np.random.default_rng(seed)
    t=p[f]
    area = np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
    t = t[rng.choice(len(f),SAMPLES,p=area/area.sum())]
    r = np.sqrt(rng.random((SAMPLES,1))); s = rng.random((SAMPLES,1))
    return np.ascontiguousarray((1-r)*t[:,0]+r*(1-s)*t[:,1]+r*s*t[:,2])


def surface_error(k,p,f,q,g,seed):
    result=[]
    for a,b,c,d in ((p,f,q,g),(q,g,p,f)):
        samples = sample_surface(a,b,seed)
        distances = np.empty(SAMPLES)
        k.lib.surface(c,d,len(d),samples,SAMPLES,distances)
        result.append(float(distances.mean()/np.linalg.norm(np.ptp(p,axis=0))))
    return result


def write_csv(path,rows):
    with path.open("w",encoding="utf8",newline="") as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def run_mesh(k,original,f,name,dest,fraction,rate,side,seed):
    p=frame(original); euler=topology(p,f)
    target=2*int(math.floor(len(f)*fraction/2+.5))
    if target<4 or target>len(f):
        raise ValueError("rounded even triangle target outside valid range")
    dest.mkdir()
    write_obj(dest/"source.obj",original,f)
    cams=cameras(); ref={}; votes=[]
    panels={}
    for size in (side,side//2):
        refs=[]
        for i,cam in enumerate(cams):
            if size==side and i<6:
                m,v=render(k,p,f,cam,size,True); votes.append(v)
            else:
                m=render(k,p,f,cam,size)
            refs.append(boundary(m))
            if size==side and i in (0,12):
                panels[("source",i)]=m
        ref[size]=refs
    ids=locksets(p,f,votes,rate)
    (dest/"locks.json").write_text(json.dumps(ids,indent=2)+"\n")
    summary=[]; views=[]
    for method in METHODS:
        used,g=reduced(k,p,f,ids[method],target)
        q=np.ascontiguousarray(p[used])
        if topology(q,g)!=euler:
            raise RuntimeError("Euler characteristic changed")
        write_obj(dest/(method+".obj"),original[used],g)
        surface_from,surface_to=surface_error(k,p,f,q,g,seed)
        for size in (side,side//2):
            errors=[]
            for i,cam in enumerate(cams):
                m=render(k,q,g,cam,size); src=ref[size][i]
                value=contour_error(src,boundary(m))
                errors.append(value)
                if size==side and i in (0,12):
                    panels[(method,i)]=m
                views.append(dict(mesh=name,method=method,pixels=size,view=i,
                             split="visible" if i<6 else "held_out",p95_px=value))
            control=max(contour_error(v,v) for v in ref[size])
            summary.append(dict(mesh=name,method=method,pixels=size,source_faces=len(f),
                           target_faces=target,actual_faces=len(g),locks=len(ids[method]),
                           euler=euler,visible=np.mean(errors[:6]),held_out=np.mean(errors[6:]),
                           surface=(surface_from+surface_to)/2,source_to_output=surface_from,
                           output_to_source=surface_to,identity=control,sample_seed=seed))
    # Raster evidence: blue missing from output, orange added; black agreement.
    sheet=Image.new("RGB",(side*5,2*(side+24)),"#ffffff")
    draw=ImageDraw.Draw(sheet)
    for row,i in enumerate((0,12)):
        orig=panels["source",i]
        for col,method in enumerate(("source",)+METHODS):
            m=panels[method,i]; rgb=np.full((side,side,3),249,np.uint8)
            rgb[m&orig]=[47,57,67]; rgb[orig&~m]=[45,158,214]; rgb[m&~orig]=[235,119,53]
            sheet.paste(Image.fromarray(rgb),(col*side,row*(side+24)+24))
            draw.text((col*side+3,row*(side+24)+3),f"{method} | {('axis +X' if row==0 else 'held 06')}",fill="#17222c")
    sheet.save(dest/"comparison.png")
    return summary,views


def statistics(rows,side):
    def selected(size, ids, method, field):
        return np.array([next(r[field] for r in rows if r["pixels"]==size and
                        r["mesh"]==name and r["method"]==method) for name in ids])
    calibration=[f"{f}-0" for f in FAMILIES]
    test=[f"{f}-{v}" for f in FAMILIES for v in (1,2,3)]
    score={m:float(selected(side,calibration,m,"held_out").mean()) for m in METHODS[:3]}
    winner=min(score,key=score.get)
    def gain(a,b):
        return None if b.mean()==0 else float(1-a.mean()/b.mean())
    result={"calibration":score,"comparator":winner,"test_meshes":len(test),"measurements":{}}
    for size in (side,side//2):
        a=selected(size,test,"silhouette","held_out"); b=selected(size,test,winner,"held_out")
        s=selected(size,test,"silhouette","surface"); t=selected(size,test,winner,"surface")
        rng=np.random.default_rng(SEED)
        idx=(rng.integers(0,3,(5000,4,3))+np.arange(4)[None,:,None]*3).reshape(5000,12)
        denominator=b[idx].mean(axis=1)
        valid=denominator>0
        boots=1-a[idx].mean(axis=1)[valid]/denominator[valid]
        ci=np.quantile(boots,[.025,.975]).tolist() if valid.all() else None
        surface_gain=gain(s,t)
        delta=None if surface_gain is None else -surface_gain
        if ci is None or delta is None:
            decision="undefined"
        elif ci[1]<.10 or delta>.05:
            decision="refuted"
        elif ci[0]>=.10:
            decision="supported"
        else:
            decision="inconclusive"
        result["measurements"][str(size)]=dict(held_silhouette=float(a.mean()),held_comparator=float(b.mean()),
            gain=gain(a,b),ci95=ci,surface_change=delta,decision=decision,
            counterexamples=[name for name,x,y in zip(test,a,b) if x>y])
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action",required=True)
    for action in ("bench","compare"):
        c=sub.add_parser(action)
        c.add_argument("--out",type=Path,required=True)
        if action=="compare":
            group=c.add_mutually_exclusive_group(required=True)
            group.add_argument("--obj",type=Path)
            group.add_argument("--family",choices=FAMILIES)
            c.add_argument("--variant",type=int,choices=range(4),default=0)
            c.add_argument("--fraction",type=float,default=.1)
            c.add_argument("--lock-rate",type=float,default=.005)
            c.add_argument("--size",type=int,default=SIDE,choices=range(32,513,2),metavar="EVEN_32_512")
    a=ap.parse_args()
    fraction=getattr(a,"fraction",.1); rate=getattr(a,"lock_rate",.005); side=getattr(a,"size",SIDE)
    if not (0<fraction<=1 and 0<=rate<=1):
        ap.error("fraction must be (0,1], lock-rate [0,1]")
    dest=a.out.resolve()
    if dest.exists():
        ap.error("output path exists; choose a new directory")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="outline-") as b, tempfile.TemporaryDirectory(dir=dest.parent,prefix=".outline-") as tmp:
        kernel=Kernel(b); out=Path(tmp)/"result"; out.mkdir()
        if a.action=="bench":
            cases=[generated_case(f,v) for f in FAMILIES for v in range(4)]
        elif a.obj:
            cases=[("custom",*read_obj(a.obj),SEED)]
        else:
            cases=[generated_case(a.family,a.variant)]
        summary=[]; views=[]
        for name,p,f,sample_seed in cases:
            s,v=run_mesh(kernel,p,f,name,out/name,fraction,rate,side,sample_seed)
            summary.extend(s);views.extend(v)
            print(f"{name}: {s[0]['source_faces']} -> {s[0]['actual_faces']}",flush=True)
        write_csv(out/"meshes.csv",summary); write_csv(out/"views.csv",views)
        (out/"protocol.json").write_text(json.dumps(dict(size=side,supersample=2,samples_per_direction=SAMPLES,
            fraction=fraction,lock_rate=rate,cameras=[c.tolist() for c in cameras()]),indent=2)+"\n")
        if a.action=="bench":
            result=statistics(summary,side)
            (out/"result.json").write_text(json.dumps(result,indent=2)+"\n")
            print(json.dumps(result,indent=2))
            # Store the complete indexed geometry once; no generated binaries.
            shutil.copyfile(out/"flute-3"/"comparison.png",out/"example.png")
            with zipfile.ZipFile(out/"geometry.zip","w",zipfile.ZIP_DEFLATED) as archive:
                for name,_,_,_ in cases:
                    for path in sorted((out/name).iterdir()):
                        member = zipfile.ZipInfo(f"{name}/{path.name}", (1980,1,1,0,0,0))
                        member.external_attr = 0o100644 << 16
                        archive.writestr(member,path.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
                    shutil.rmtree(out/name)
        out.rename(dest)


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as err:
        sys.exit(f"outline-budget: {err}")
