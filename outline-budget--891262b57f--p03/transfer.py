"""Measure paired transfer after rotating the six training cameras in world space."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
import zipfile

import numpy as np
from scipy.spatial.transform import Rotation

import silhouette as s


def camera_frames():
    canonical = np.array(s.cameras()[:6])
    result = {}
    for name, axis, degrees in (("canonical",[0,0,1],0),("tilt31",[1,2,3],31),
                                ("tilt67",[2,-1,3],67)):
        axis=np.asarray(axis,float)
        rotation=Rotation.from_rotvec(axis/np.linalg.norm(axis)*math.radians(degrees))
        result[name]=rotation.apply(canonical)
    return result


def jaccard(a,b):
    a,b=set(a),set(b)
    return len(a&b)/len(a|b) if a|b else 1.


def scores(k,p,f,cams,reference):
    return [s.contour_error(ref,s.boundary(s.render(k,p,f,cam,s.SIDE)))
            for cam,ref in zip(cams,reference)]


def fold(rows,key):
    def mean(field):
        return float(np.mean([r[field] for r in rows]))
    base=mean("free_held_px"); current=mean("held_px")
    surfbase=mean("free_surface")
    return dict(frame=key,mesh_count=len(rows),held_px=current,free_held_px=base,
                gain=1-current/base if base else None,
                surface_change=mean("surface")/surfbase-1 if surfbase else None,
                mean_lock_jaccard=mean("lock_jaccard"),worse_than_free=sum(
                    r["held_px"]>r["free_held_px"] for r in rows))


def experiment(k,out):
    frames=camera_frames()
    held=s.cameras()[6:]
    configuration={}
    for name,cam in frames.items():
        angle=np.rad2deg(np.arccos(np.clip((cam@np.array(held).T).max(),-1,1)))
        configuration[name]={"visible":cam.tolist(),"min_separation_degrees":float(angle)}
    (out/"cameras.json").write_text(json.dumps({"training":configuration,"evaluation":[v.tolist() for v in held]},indent=2)+"\n")
    meshes,views=[],[]
    with zipfile.ZipFile(out/"rotated-models.zip","w") as archive:
        for family in s.FAMILIES:
            for variant in (1,2,3):
                name,original,f,seed=s.generated_case(family,variant)
                p=s.frame(original); euler=s.topology(p,f); target=2*math.floor(len(f)*.1/2+.5)
                ref=[s.boundary(s.render(k,p,f,v,s.SIDE)) for v in held]
                keep,g=s.reduced(k,p,f,[],target)
                base=scores(k,p[keep],g,held,ref)
                base_surface=float(np.mean(s.surface_error(k,p,f,p[keep],g,seed)))
                canonical=None
                for frame,training in frames.items():
                    votes=[s.render(k,p,f,cam,s.SIDE,True)[1] for cam in training]
                    locks=s.locksets(p,f,votes,.005)["silhouette"]
                    reversed_locks=s.locksets(p,f,list(reversed(votes)),.005)["silhouette"]
                    if locks!=reversed_locks:
                        raise RuntimeError("voting-order negative control failed")
                    if canonical is None:
                        canonical=locks
                    keep,g=s.reduced(k,p,f,locks,target)
                    current=p[keep]
                    if s.topology(current,g)!=euler:
                        raise RuntimeError("topology changed")
                    values=scores(k,current,g,held,ref)
                    surf=float(np.mean(s.surface_error(k,p,f,current,g,seed)))
                    meshes.append(dict(mesh=name,frame=frame,actual_faces=len(g),locks=" ".join(map(str,locks)),
                        lock_jaccard=jaccard(locks,canonical),held_px=float(np.mean(values)),free_held_px=float(np.mean(base)),
                        surface=surf,free_surface=base_surface,reverse_order_same=int(locks==reversed_locks)))
                    for i,(v,b) in enumerate(zip(values,base)):
                        views.append(dict(mesh=name,frame=frame,held_view=i,p95_px=v,free_p95_px=b))
                    geometry=out/"current.obj"
                    s.write_obj(geometry,original[keep],g)
                    member=zipfile.ZipInfo(f"{name}/{frame}.obj",(1980,1,1,0,0,0))
                    member.external_attr=0o100644<<16
                    archive.writestr(member,geometry.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
                    geometry.unlink()
                print(f"{name}: three camera frames at {target} faces",flush=True)
    s.write_csv(out/"meshes.csv",meshes);s.write_csv(out/"views.csv",views)
    results=[fold([r for r in meshes if r["frame"]==key],key) for key in frames]
    (out/"result.json").write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results,indent=2))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    dest=ap.parse_args().out.resolve()
    if dest.exists():
        ap.error("output path exists; choose a new directory")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="outline-transfer-") as build, tempfile.TemporaryDirectory(
            dir=dest.parent,prefix=".outline-transfer-") as tmp:
        out=Path(tmp)/"result";out.mkdir()
        experiment(s.Kernel(build),out)
        out.rename(dest)


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,RuntimeError) as err:
        sys.exit(f"outline-transfer: {err}")
