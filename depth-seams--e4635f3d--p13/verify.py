"""Analytic, independent integration, file round trip and public command checks."""
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

import deep


def v(sid,z,back,a,color):
    return dict(kind="volume",id=sid,z=z,back=back,rgba=[*(a*c for c in color),a])


def s(sid,z,rgba,order=0):
    return dict(kind="surface",id=sid,z=z,order=order,rgba=rgba)


def actual(raw,cut=None):
    return np.array(deep.evaluate(deep.split([deep.normalize(x) for x in raw],cut))[0])


def reference(raw, n):
    """Independent midpoint optical integration across the unsplit source ray.
    Surface depths are exact. Volume boundaries generally fall inside quadrature cells.
    """
    volumes = [a for a in raw if a["kind"]=="volume"]
    surfaces = sorted([a for a in raw if a["kind"]=="surface"],key=lambda a:(a["z"],a["order"],a["id"]))
    lo = min(a["z"] for a in raw)
    hi = max(a.get("back",a["z"]) for a in raw)
    out = np.zeros(4)
    T = 1.
    for item in [*surfaces,None]:
        end = item["z"] if item else hi
        if end>lo:
            steps = max(1,math.ceil((end-lo)/(hi-min(a["z"] for a in raw))*n))
            dz=(end-lo)/steps
            points=lo+(np.arange(steps)+.5)*dz
            sigma=np.zeros(steps)
            emission=np.zeros((steps,3))
            for m in volumes:
                a=m["rgba"][3]
                density=-np.log1p(-a)/(m["back"]-m["z"])
                active=(points>=m["z"]) & (points<m["back"])
                sigma[active]+=density
                if a:
                    emission[active]+=density*np.array(m["rgba"][:3])/a
            # Use midpoint source emission, including a within-cell half attenuation.
            depth=np.concatenate(([0.],np.cumsum(sigma[:-1]*dz)))+.5*sigma*dz
            weight=T*np.exp(-depth)*dz
            out[:3]+=weight@emission
            out[3]+=weight@sigma
            T*=math.exp(-float(sigma.sum())*dz)
        if item:
            out+=T*np.array(item["rgba"])
            T*=1-item["rgba"][3]
        lo=end
    return out


def command(*args, success=True):
    p=subprocess.run([sys.executable,"-B","depth_seams.py",*map(str,args)],text=True,capture_output=True)
    assert (p.returncode==0)==success, (p.args,p.stderr)
    return p


def check():
    stats={}
    fog=v("fog",0,2,.75,[0,0,1])
    sign=s("sign",1,[1,0,0,1])
    np.testing.assert_array_equal(actual([fog,sign]),[.5,0,.5,1])
    np.testing.assert_allclose(actual([fog],1),[0,0,.5,.5],rtol=1e-15)
    np.testing.assert_array_equal(actual([fog,s("fg",0,[1,0,0,1])]),[1,0,0,1])
    np.testing.assert_array_equal(actual([fog,s("bg",2,[1,0,0,1])]),[.25,0,.75,1])
    np.testing.assert_array_equal(actual([s("a",0,[.4,0,0,.5]),s("b",0,[0,.8,0,1])]),[.4,.4,0,1])
    np.testing.assert_array_equal(actual([s("a",0,[.4,0,0,.5],1),s("b",0,[0,.8,0,1],0)]),[0,.8,0,1])
    np.testing.assert_array_equal(actual([v("smoke",0,1,1e-18,[.5,0,0])]),[5e-19,0,0,1e-18])
    raw=[v("a",.113,5.711,.793,[.16,1.4,.25]),v("b",1.245,6.28,.451,[.86,.17,.21]),
         s("film",2.134,[.11,.04,.08,.21]),s("distant",6.983,[.03,.23,.58,.89])]
    expected=actual(raw)
    stats["reference"]=[dict(cells=n,rgba=ref.tolist(),max_abs_error=float(np.max(abs(ref-expected))))
                        for n in [400,4000,40000] for ref in [reference(raw,n)]]
    assert stats["reference"][-1]["max_abs_error"]<4e-5
    stats["production_rgba"]=expected.tolist()
    stats["permutations"]=0
    for order in itertools.permutations(raw):
        np.testing.assert_array_equal(actual(order),expected)
        stats["permutations"]+=1
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        deep.write(tmp/"layers.json",1,1,[raw])
        insert=[s("new",3.277,[.07,.06,.1,.97])]
        deep.write(tmp/"insert.json",1,1,[insert])
        command("compose",tmp/"layers.json","-o",tmp/"one")
        command("compose",tmp/"one/merged.deep.json.gz",tmp/"insert.json","-o",tmp/"twice")
        command("compose",tmp/"layers.json",tmp/"insert.json","-o",tmp/"direct")
        twice=np.load(tmp/"twice/linear.npy")
        direct=np.load(tmp/"direct/linear.npy")
        stats["reopened_error"]=float(np.max(abs(twice-direct)))
        assert stats["reopened_error"]<1e-14
        assert np.array_equal(Image.open(tmp/"twice/flat.png"), Image.open(tmp/"direct/flat.png"))
        command("compose",tmp/"one/merged.deep.json.gz","--move","a",1.25,"-o",tmp/"shifted")
        moved=[dict(i,z=i["z"]+1.25,back=i["back"]+1.25) if i.get("id")=="a" else i for i in raw]
        stats["reopened_move_error"]=float(np.max(abs(np.load(tmp/"shifted/linear.npy")[0,0]-actual(moved))))
        assert stats["reopened_move_error"]<1e-14
        command("compose",tmp/"layers.json","--move","typo",0,"-o",tmp/"bad",success=False)
        deep.write(tmp/"opaque.json",2,1,[[],[v("illegal",0,1,1,[1,0,0])]])
        err=command("compose",tmp/"opaque.json","-o",tmp/"bad",success=False)
        assert "pixel (1,0)" in err.stderr and not (tmp/"bad").exists()
        deep.write(tmp/"opaque.json",2,1,[[],[sign]])
        command("compose",tmp/"opaque.json","-o",tmp/"bad")
        command("compose",tmp/"opaque.json","-o",tmp/"bad",success=False)
        command("compose",tmp/"opaque.json",tmp/"insert.json","-o",tmp/"mismatch",success=False)
        deep.write(tmp/"mask.json",1,1,[[s("mask",1,[0,0,0,1])]])
        deep.write(tmp/"layer.json",1,1,[[fog,sign]])
        command("compose",tmp/"layer.json","--holdout",tmp/"mask.json","--at",0,0,"-o",tmp/"cut")
        cut=np.load(tmp/"cut/linear.npy")[0,0]
        np.testing.assert_array_equal(cut,[0,0,.5,.5])
        assert json.loads((tmp/"cut/trace.json").read_text())["holdout_depth"]==1.
        stats["mid_volume_holdout"]=cut.tolist()
        trace=command("trace",tmp/"cut/merged.deep.json.gz",0,0,"--json")
        assert json.loads(trace.stdout)["linear_premultiplied_rgba"]==cut.tolist()
    return stats


if __name__=="__main__":
    print(json.dumps(check(), indent=2))
