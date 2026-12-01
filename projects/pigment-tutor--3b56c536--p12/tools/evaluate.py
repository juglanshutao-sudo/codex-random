"""Frozen per-plate results, real detail and fitted probabilities."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from pigment import ROOT, fit, scores, library, labels, mask_image, score16, annotated, sha
from plates import make, sparse

def benchmark():
    train=[("seed-11",make(11)[0],sparse(11,6))]
    corr=("seed-23",make(23)[0],sparse(23,3))
    rows=[]
    delta={}
    for mode in ("rgb","texture"):
        before=fit(train,mode)
        after=fit(train+[corr],mode,2)
        for name,m in (("before",before),("corrected",after)):
            for seed in (41,47,59):
                im,actual,thin=make(seed)
                sc=scores(im,m)
                for threshold in (.35,.5,.65):
                    pred=sc>=threshold
                    tp=int((pred&actual).sum())
                    union=int((pred|actual).sum())
                    recalled=int((pred&thin).sum())
                    rows.append(dict(mode=mode,stage=name,seed=seed,threshold=threshold,
                                     intersection=tp,union=union,iou=tp/union,
                                     thin_tp=recalled,thin_count=int(thin.sum()),thin_recall=recalled/thin.sum()))
        a,b=(scores(corr[1],model)>=.5 for model in (before,after))
        outside=labels(corr[1].size,corr[2])==0
        delta[mode]=dict(unpainted=int(outside.sum()),changed_outside=int(((a!=b)&outside).sum()),
                         corrected_fit_sources=[s["id"] for s in after["sources"]])
    return {"trials":rows,"correction_transfer":delta}

def main():
    ev=ROOT/"evidence"
    (ev/"trials.json").write_text(json.dumps(benchmark(),indent=2)+"\n")
    train=[("sprig",make(11)[0],sparse(11,6))]
    correction=("tendril",make(23)[0],sparse(23,3))
    refit=fit(train+[correction],"texture",2)
    session={"format":"pigment-tutor/1","active":"tendril","threshold":.5,"model":refit,
             "plates":[{"id":key,"name":{"sprig":"Sprig proof","tendril":"Tendril proof"}[key],
                        "strokes":st} for key,_,st in train+[correction]]}
    (ev/"corrected-session.json").write_text(json.dumps(session,indent=2)+"\n")
    im=library("museum")
    strokes=json.loads((ROOT/"assets"/"museum-strokes.json").read_text())
    model=fit([("museum",im,strokes)],"texture")
    (ev/"museum-model.json").write_text(json.dumps(model,indent=2)+"\n")
    sc=scores(im,model)
    score16(sc).save(ev/"museum-score16.png")
    mask_image(sc,.5).save(ev/"museum-mask.png")
    annotated(im,strokes).save(ev/"museum-annotated.png")
    record={"source_sha256":sha((ROOT/"assets"/"met-68421.jpg").read_bytes()),
            "crop_xyxy":[8,240,472,540],"origin":"upper left","working":[464,300],
            "threshold":.5,"foreground_pixels":int((sc>=.5).sum()),"total":int(sc.size),
            "paper_pixels_labeled":model["counts"][0],"pigment_pixels_labeled":model["counts"][1],
            "label_colors":{"paper":"#24b5b5","pigment":"#ec5b30"}}
    (ev/"museum-record.json").write_text(json.dumps(record,indent=2)+"\n")

if __name__=="__main__":
    main()
