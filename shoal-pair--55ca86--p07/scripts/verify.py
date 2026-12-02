"""Independent GDAL geometry/value checks and CLI regression cases. Run from project root."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import h5py
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
os.environ["GDAL_PAM_ENABLED"]="NO"
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
FIXED=Path("samples/D00158_MB_4m_MLLW_1of11.bag")
VR=Path("samples/D00158_MB_VR_MLLW_7of11.bag")


def run(*args, fail=False):
    result=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    if (result.returncode != 0) != fail:
        raise AssertionError(f"{args}: {result.returncode}, {result.stderr}")
    return result.stdout


def audit(src,dst,*opts,fail=False):
    return run(sys.executable,"shoal.py",src,"--out",dst,*opts,fail=fail)


def records(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def info(path,*args):
    return json.loads(run("gdalinfo","-json",*args,path))


def close(a,b):
    return math.isclose(float(a),float(b),rel_tol=0,abs_tol=3e-6)


def compare_geometry(src,stats):
    g=info(src)
    width,height=g["size"]
    x,dx,_,yn,_,negdy=g["geoTransform"]
    assert (width,height)==(int(stats["cols"]),int(stats["rows"]))
    for a,b in [(x+dx/2,stats["sw_center_x"]),(yn+(height-.5)*negdy,stats["sw_center_y"]),
                (dx,stats["dx"]),(-negdy,stats["dy"])]:
        assert close(a,b), (src,a,b)
    return dict(name=stats["layer"],size=g["size"],geotransform=g["geoTransform"])


def hashes(folder):
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}


def verify():
    checks={}
    with tempfile.TemporaryDirectory() as temp:
        t=Path(temp)
        fixed,vr,gap=t/"fixed",t/"vr",t/"gap"
        audit(FIXED,fixed,"--block",17)
        audit(VR,vr,"--block",1,"--threshold",25)
        audit("samples/derived-one-gap.bag",gap,"--block",7)
        for source,dst,opts in ((FIXED,fixed,[]),(VR,vr,["--threshold",25])):
            second=t/(dst.name+"-different-block")
            audit(source,second,"--block",113,*opts)
            assert hashes(dst)==hashes(second)
        for name,result in (("fixed",fixed),("vr",vr),("one-gap",gap)):
            assert hashes(result)==hashes(Path("demo")/name), name
        checks["shipped_demo"]="all 18 exported files match fresh runs"
        checks["chunk_equivalence"]="all output bytes matched, fixed 17/113 and VR 1/113"
        sr=records(fixed/"layers.csv")[0]
        assert int(sr["valid_elevation"])==int(sr["paired"])==175668
        assert float(sr["effective_paired_area"])==175668*16
        assert "Northeast" in json.loads((fixed/"report.json").read_text())["metadata"]["warnings"][0]
        checks["fixed_geometry"]=compare_geometry(FIXED,sr)
        stats={s["layer"]:s for s in records(vr/"layers.csv")}
        index=info(VR,"-oo","MODE=LIST_SUPERGRIDS")["metadata"]["SUBDATASETS"]
        names={k:v for k,v in index.items() if k.endswith("_NAME")}
        gdal_ids={"fine-"+v.split(":")[-2]+"-"+v.split(":")[-1]:v for v in names.values()}
        assert set(stats)=={"parent",*gdal_ids} and len(gdal_ids)==39
        checks["vr_geometry"]=[compare_geometry(VR,stats["parent"])]
        for name,p in gdal_ids.items():
            checks["vr_geometry"].append(compare_geometry(p,stats[name]))
        assert float(stats["parent"]["effective_depth_area"])==0
        # Independent reference on originals: GDAL raster rows count from north.
        checks["sampled_nodes"]=[]
        nodes=records(vr/"nodes.csv")
        for layer,row,col in (("parent",12,12),("fine-2-3",8,22)):
            p=gdal_ids.get(layer,VR)
            node=next(n for n in nodes if (n["layer"],int(n["row"]),int(n["col"]))==(layer,row,col))
            i=info(p)
            px,ln=col,i["size"][1]-1-row
            raw=run("gdallocationinfo","-valonly",p,px,ln).split()
            x,dx,_,yn,_,dy=i["geoTransform"]
            assert close(node["x"],x+(px+.5)*dx) and close(node["y"],yn+(ln+.5)*dy)
            assert close(node["elevation"],raw[0]) and close(node["uncertainty"],raw[1])
            checks["sampled_nodes"].append(dict(layer=layer,native_rc=[row,col],gdal_pixel_line=[px,ln],
                                               values=raw,center=[x+(px+.5)*dx,yn+(ln+.5)*dy]))
        planted=records(gap/"nodes.csv")
        assert len(planted)==1 and planted[0]["kind"]=="missing_uncertainty"
        expected=checks["sampled_nodes"][-1]
        assert (planted[0]["layer"],int(planted[0]["row"]),int(planted[0]["col"]))==("fine-2-3",8,22)
        assert close(planted[0]["x"],expected["center"][0]) and close(planted[0]["y"],expected["center"][1])
        assert len(records(gap/"regions.csv"))==1
        geo=json.loads((gap/"nodes.geojson").read_text())["features"][0]
        ll=geo["geometry"]["coordinates"]
        # A refinement has its own transform. Supply its source raster to gdaltransform.
        tr=subprocess.run(["gdaltransform","-t_srs","OGC:CRS84",gdal_ids["fine-2-3"]],
                          input="22.5 31.5\n",capture_output=True,text=True,check=True)
        lon,lat,*_=map(float,tr.stdout.split())
        assert close(ll[0],lon) and close(ll[1],lat)
        checks["single_injection"]={"node":planted[0],"longitude_latitude":ll}
        # Regenerate and compare *all* refinement records. Only one field differs.
        rebuilt=t/"regenerated.bag"
        run(sys.executable,"scripts/make_variant.py",VR,rebuilt)
        with h5py.File(VR) as orig,h5py.File(rebuilt) as rebuilt_file,h5py.File("samples/derived-one-gap.bag") as shipped:
            a=orig["BAG_root/varres_refinements"][:]
            b=rebuilt_file["BAG_root/varres_refinements"][:]
            assert np.array_equal(b,shipped["BAG_root/varres_refinements"][:])
            assert np.array_equal(a["depth"],b["depth"])
            assert np.argwhere(a["depth_uncrt"]!=b["depth_uncrt"]).tolist()==[[0,6690]]
        # Four-neighbor, zero/negative/nonfinite and independent per-band fill checks.
        edge=t/"boundaries.bag"
        shutil.copyfile(VR,edge)
        with h5py.File(edge,"r+") as f:
            z=f["BAG_root/elevation"]
            g=f["BAG_root"]
            old=g["uncertainty"][:]
            del g["uncertainty"]
            u=g.create_dataset("uncertainty",data=np.where(old==1e6,999999.,old),fillvalue=999999.)
            for r,c,e,err in ((0,0,0,0),(0,1,0,999999),(1,1,-1,float("nan")),(2,0,4,999999),
                              (0,2,-1,-3),(0,3,float("inf"),1)):
                z[r,c],u[r,c]=e,err
        edge_out=t/"edge"
        audit(edge,edge_out,"--layer","parent","--block",1,"--bbox",595926,2796820,599000,2798800)
        regions=records(edge_out/"regions.csv")
        assert sorted(int(z["nodes"]) for z in regions if z["kind"]=="missing_uncertainty")==[1,3]
        e=records(edge_out/"layers.csv")[0]
        assert all(int(e[k])==v for k,v in (("missing_uncertainty",4),("negative_uncertainty",1),("orphan_uncertainty",1),("zero_uncertainty",1)))
        checks["boundary_fixture"]={k:e[k] for k in ("missing_uncertainty","negative_uncertainty","orphan_uncertainty","zero_uncertainty")}
        # Empty crop, nonexistent layer, destination guard and invalid bounds.
        empty=t/"empty"
        audit(VR,empty,"--layer","fine-2-3","--bbox",0,0,1,1)
        assert not records(empty/"nodes.csv") and int(records(empty/"layers.csv")[0]["selected"])==0
        for opts in (["--layer","fine-99-99"],["--bbox",1,1,0,0],["--threshold","nan"]):
            audit(VR,t/"rejected",*opts,fail=True)
            assert not (t/"rejected").exists()
        audit(VR,empty,fail=True)
        checks["errors_and_bounds"]=["empty bbox","unknown layer","reversed bbox","NaN threshold","existing output"]
    checks["gdal"]=run("gdalinfo","--version").strip()
    print(json.dumps(checks,ensure_ascii=False,indent=2))

if __name__=="__main__":
    verify()
