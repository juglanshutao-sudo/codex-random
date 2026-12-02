from pathlib import Path
import sys,json
import numpy as np
from PIL import Image
sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/"tools")]
from pigment import fit,scores,labels,sha,library
from plates import make,sparse

# Split by raw raster bytes; recompute metric from a 2-by-2 contingency table.
seeds=[11,23,41,47,59,101]
hashes={s:sha(make(s)[0].tobytes()) for s in seeds}
assert len(set(hashes.values()))==len(seeds)
print("independently hashed training correction heldout extra seed",*[(s,h[:12]) for s,h in hashes.items()])
published=json.loads(Path("evidence/trials.json").read_text())["trials"]
train=[("11",make(11)[0],sparse(11,6))]
extra=[("23",make(23)[0],sparse(23,3))]
for mode in ("rgb","texture"):
    before=fit(train,mode);after=fit(train+extra,mode,2)
    for stage,m in [("before",before),("corrected",after)]:
        assert {p["pixels_sha256"] for p in m["sources"]}==({hashes[11]} if stage=="before" else {hashes[11],hashes[23]})
        for seed in (41,47,59,101):
            im,truth,thin=make(seed);pred=scores(im,m)>=.5
            tn,fp,fn,tp=np.bincount(2*truth.astype(int).ravel()+pred.ravel(),minlength=4)
            quality=(tp/(fp+fn+tp),np.mean(pred[thin]))
            if seed!=101:
                ref=next(r for r in published if (r["seed"],r["mode"],r["stage"],r["threshold"])==(seed,mode,stage,.5))
                assert np.allclose(quality,(ref["iou"],ref["thin_recall"]))
            print(mode,stage,seed,*(f"{v:.4f}" for v in quality))
    im=make(23)[0]
    outside=labels(im.size,extra[0][2])==0
    print("changed unpainted",mode,np.count_nonzero(((scores(im,before)>=.5)!=(scores(im,after)>=.5))&outside))
im=library("museum")
with Image.open("assets/met-68421.jpg") as original:
    print("original/delivered detail",original.size,im.size,"crop agrees",np.array_equal(np.asarray(im),np.asarray(original.crop((8,240,472,540)))))
