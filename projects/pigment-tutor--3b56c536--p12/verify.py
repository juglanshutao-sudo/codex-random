"""Noninteractive CPU verification, no browser sockets and no output mutation."""
import json
import os
import sys
import io
import base64
from pathlib import Path
os.environ["OPENBLAS_NUM_THREADS"]="1"
from PIL import Image
import numpy as np
import pigment
from server import bootstrap, read_project, call
from pigment import ROOT
sys.path.insert(0,str(ROOT/"tools"))
from evaluate import benchmark
from plates import make,sparse
from probe import run as probe

def read(name):
    return json.loads((ROOT/"evidence"/name).read_text())

def reject(f,substring):
    try:f()
    except ValueError as e:
        assert substring.lower() in str(e).lower(),str(e)
    else:raise AssertionError("Expected rejection for "+substring)

def direct_oracle():
    # Direct clamped neighborhood enumeration independently checks filter origin and boundary behavior.
    a=np.random.default_rng(100).integers(0,256,(5,6,3),dtype=np.uint8)
    im=Image.fromarray(a)
    actual=pigment.channels(im,"texture")
    light=np.einsum("ijk,k->ij",a/255,np.array([.2126,.7152,.0722]))
    def v(y,x):return light[min(4,max(0,y)),min(5,max(0,x))]
    for y in range(5):
        for x in range(6):
            vec=list(a[y,x]/255)
            for r in (1,4):
                win=[v(j,i) for j in range(y-r,y+r+1) for i in range(x-r,x+r+1)]
                vec.extend([np.mean(win),np.std(win)])
            vec.append(np.hypot(v(y,x+1)-v(y,x-1),v(y+1,x)-v(y-1,x))/2)
            np.testing.assert_allclose(actual[y,x],vec,atol=2e-14)
    sample=bootstrap()
    m=sample["model"]
    im=pigment.library("museum")
    t=pigment.channels(im,"texture")
    ours=pigment.scores(im,m)
    for y,x in ((0,0),(165,380),(299,463)):
        logit=m["weights"][-1]+sum((v-u)/s*w for v,u,s,w in zip(t[y,x],m["mean"],m["scale"],m["weights"]))
        assert abs(ours[y,x]-1/(1+np.exp(-logit)))<1e-12

def main():
    from query_trial import trial
    query=trial()
    assert query==read("query-trial.json")
    field=np.full((30,30),.1)
    field[1,2]=.49;field[27,26]=.5
    painted=np.zeros(field.shape,bool);painted[0,0]=True
    items=pigment.uncertain_regions(field,painted)
    assert len(items)==1 and items[0]["point"]==[26,27] and items[0]["bounds"]==[24,24,30,30]
    assert not pigment.uncertain_regions(np.zeros((2,1)),np.zeros((2,1),bool))
    assert all(v["changed_outside"]>0 for v in query["arms"].values())
    direct_oracle()
    v0=read("v0.json")
    assert probe(False)==v0["rgb_intensity"] and probe(True)==v0["local_spread"]
    exp=benchmark();assert exp==read("trials.json")
    assert len(exp["trials"])==36
    assert all(x["changed_outside"]>0 and x["corrected_fit_sources"]==["seed-11","seed-23"]
               for x in exp["correction_transfer"].values())
    # Geometry oracle is independent of the model and predictions. Check brush purity and held-out palettes.
    for seed,n in ((11,6),(23,3)):
        im,truth,thin=make(seed)
        labels=pigment.labels(im.size,sparse(seed,n))
        assert np.all(truth[labels==2]) and not truth[labels==1].any()
        assert (thin & ~truth).sum()==0
        assert im.tobytes()==pigment.library("sprig" if seed==11 else "tendril").tobytes()
    sample=bootstrap();plates=read_project(sample)
    assert [p[0] for p in plates]==["museum","sprig","tendril"]
    m=sample["model"];im=pigment.library("museum")
    m2=pigment.fit(plates,"texture")
    np.testing.assert_allclose(m["weights"],m2["weights"],atol=1e-9)
    a=pigment.scores(im,m)
    np.testing.assert_array_equal(a,pigment.scores(im,json.loads(json.dumps(m))))
    assert pigment.mask_image(a,.5).tobytes()==Image.open(ROOT/"evidence/museum-mask.png").tobytes()
    assert pigment.score16(a).tobytes()==Image.open(ROOT/"evidence/museum-score16.png").tobytes()
    assert pigment.annotated(im,plates[0][2]).tobytes()==Image.open(ROOT/"evidence/museum-annotated.png").tobytes()
    meta=read("museum-record.json")
    assert pigment.sha((ROOT/"assets/met-68421.jpg").read_bytes())==meta["source_sha256"]
    with Image.open(ROOT/"assets/met-68421.jpg") as src:
        assert src.crop(meta["crop_xyxy"]).tobytes()==im.tobytes()
    for explicit_null in (False,True):
        unfitted=bootstrap()
        if explicit_null:unfitted["model"]=None
        else:del unfitted["model"]
        assert call("validate",{"project":unfitted})["valid"]
        reject(lambda:call("score",{"project":unfitted}),"fit the model")
        reject(lambda:call("export",{"project":unfitted,"kind":"mask"}),"fit the model")
        restored=call("fit",{"project":unfitted,"mode":"texture"})
        assert restored["revision"]==1 and restored["counts"]==m["counts"]
    corrected=read("corrected-session.json")
    cp=read_project(corrected)
    rec=pigment.fit(cp,"texture",2)
    np.testing.assert_allclose(rec["weights"],corrected["model"]["weights"],atol=1e-9)
    subset=np.vstack([pigment.channels(i,"texture")[pigment.labels(i.size,s)>0] for _,i,s in cp])
    np.testing.assert_allclose(rec["mean"],subset.mean(0),atol=1e-12)
    reject(lambda:pigment.fit([],"rgb"),"paper and pigment")
    reject(lambda:pigment.fit([("m",im,plates[0][2][:1])],"rgb"),"both paper and pigment")
    reject(lambda:pigment.labels(im.size,[{"points":[],"radius":1,"label":"paper"}]),"empty")
    reject(lambda:pigment.labels(im.size,[{"points":[[-1,0]],"radius":2,"label":"paper"}]),"coordinates")
    amended=json.loads(json.dumps(sample));amended["model"]["scale"][0]=0
    reject(lambda:read_project(amended),"scale")
    amended=json.loads(json.dumps(sample));amended["model"]["sources"][0]["pixels_sha256"]="broken"
    reject(lambda:read_project(amended),"provenance")
    reject(lambda:call("upload",{"raw":base64.b64encode(b"arbitrary").decode()}),"readable")
    buf=io.BytesIO();Image.new("RGBA",(1000,400),(1,2,3,0)).save(buf,"PNG")
    up=call("upload",{"raw":base64.b64encode(buf.getvalue()).decode(),"name":"alpha"})
    new={"format":"pigment-tutor/1","active":up["id"],"plates":[up],"threshold":.5,"model":None}
    ras=read_project(new)[0][1]
    assert up["transform"]["source"]==[1000,400] and ras.size==(640,256) and ras.getpixel((1,1))==(255,255,255)
    print("Verified V0 probe, both frozen models × three seeds × three cutoffs × two stages, outside-brush changes,")
    print("independent numerical oracles, sparse labels, both saved models, museum PNGs, upload transforms and input errors.")
    print("Verified omitted/null model imports, region ranking at partial edges, and both six-query corrective workflows.")
if __name__=="__main__":main()
