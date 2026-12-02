"""Rebuild edition, check its causal record and exercise public CLI failure paths."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
import gzip

from growth import grow
import history

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "edition-0073"


def require(value, msg):
    if not value:
        raise AssertionError(msg)


def command(*args, code=0):
    p = subprocess.run([sys.executable,str(ROOT/"salt.py"),*map(str,args)],capture_output=True,text=True)
    require(p.returncode==code,f"unexpected exit {p.returncode}: {p.stderr}")
    return p


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def bad(r,msg):
    try:
        history.validate(r)
    except ValueError as e:
        require(msg in str(e),f"expected rejection for {msg}, got {e}")
    else:
        raise AssertionError(f"validator accepted corrupt {msg}")


def run():
    report={}
    ref=json.loads((FIXTURE/"manifest.json").read_text())
    with TemporaryDirectory(prefix="salt-check-") as scratch:
        tmp=Path(scratch)
        full=tmp/"edition"
        command("grow","--edition",ref["edition"],"--particles",ref["particles"],"--masks",*ref["masks"],
                "--budget",ref["budget_per_plate"],"--score",ref["score"],"--out",full)
        require({p.name for p in FIXTURE.iterdir()} == {p.name for p in full.iterdir()},"changed file set")
        for name,sig in ref["sha256"].items():
            require(sha(full/name)==sha(FIXTURE/name)==sig,f"artifact digest mismatch: {name}")
        require(sha(full/"manifest.json")==sha(FIXTURE/"manifest.json"),"manifest mismatch")
        report["identical_files"]=len(list(full.iterdir()))
        records=[history.read(p) for p in sorted(full.glob("*.gz"))]
        report["validated_launch_endings"]=sum(len(r["launches"]) for r in records)
        report["causally_validated_deposits"]=sum(len(r["events"]) for r in records)
        for p in full.glob("*.svg"):
            require(ElementTree.parse(p).getroot().tag.endswith("}svg"),"invalid SVG")
        from PIL import Image
        for p in full.glob("*.png"):
            with Image.open(p) as im:
                im.load()
                require(im.width>=1100 and im.mode=="RGB",f"invalid print raster: {p}")
        geometries=[{tuple(e[:2]) for e in r["events"]} for r in records]
        report["controlled_mask_jaccard"]=[
            round(len(geometries[i]&geometries[j])/len(geometries[i]|geometries[j]),6)
            for i,j in ((0,1),(0,2),(1,2))]
        require(max(report["controlled_mask_jaccard"])<.9,"mask control lost")
        r=records[0]
        prefix=grow(r["edition"],r["mask"],17,10000)
        require(prefix["events"]==r["events"][:17],"target changed the prefix")
        changed=grow(r["edition"]+1,r["mask"],17,10000)
        require(prefix["events"]!=changed["events"],"edition has no effect")
        for mutation,msg in (([r["events"][0][0],r["events"][0][1],0,0],"invalid parent"),
                             ([-1,2,0,0],"outside printing area"),
                             ([*r["seeds"][0],*r["seeds"][0]],"duplicate")):
            copy=deepcopy(r)
            copy["events"][0]=mutation
            bad(copy,msg)
        copy=deepcopy(r)
        copy["walk_steps"]=copy["attempts"]*copy["step_cap"]+1
        bad(copy,"step bound")
        copy=deepcopy(r)
        copy["mask"]="shoals"
        bad(copy,"seed geometry")
        swapped=tmp/"swapped.gz"
        with gzip.open(swapped,"wb") as archive:
            archive.write(json.dumps(copy).encode())
        failure=command("replay",swapped,"--out",tmp/"misnamed","--vector-only",code=1)
        require("seed geometry" in failure.stderr and not (tmp/"misnamed").exists(),"mislabeled archive accepted")
        index=next(i for i,row in enumerate(r["launches"]) if row[0]==0)
        copy=deepcopy(r)
        copy["launches"][index][2]+=1
        bad(copy,"launch attachment mismatch")
        index=next(i for i,row in enumerate(r["launches"]) if row[0]==2)
        copy=deepcopy(r)
        copy["launches"][index][1]-=1
        bad(copy,"early timeout")
        replay=tmp/"replay"
        command("replay",full/"01-fault.json.gz","--out",replay,"--vector-only")
        require(sha(replay/"replay.svg")==sha(full/"replay.svg"),"archived replay mismatch")
        command("replay",full/"01-fault.json.gz","--out",tmp/"blue","--score","nocturne","--vector-only")
        require(sha(tmp/"blue/replay.svg")!=sha(replay/"replay.svg"),"score ignored")
        partial=tmp/"partial"
        p=command("grow","--particles",50,"--budget",0,"--out",partial,"--vector-only",code=2)
        require("partial" in p.stderr.lower() and "PARTIAL" in (partial/"triptych.svg").read_text(),"missing partial diagnostic")
        require(all(history.read(p)["fates"]["attached"]==0 for p in partial.glob("*.gz")),"phantom deposit")
        nonzero=tmp/"limited"
        command("grow","--particles",100,"--budget",5,"--out",nonzero,"--vector-only",code=2)
        saved=tmp/"saved"
        p=command("replay",nonzero/"01-fault.json.gz","--out",saved,"--vector-only")
        require("PARTIAL" in p.stdout and "2/100" in p.stdout,"CLI hides partial target")
        for artifact in (saved/"replay.svg",nonzero/"replay.svg"):
            contents=artifact.read_text()
            require("PARTIAL" in contents and "2/100" in contents and "budget exhausted" in contents,
                    "standalone partial history hides its stop condition")
        p=command("grow","--out",full,code=1)
        require("empty directory" in p.stderr,"existing art not protected")
        broken=tmp/"broken.gz"
        broken.write_bytes((full/"01-fault.json.gz").read_bytes()[:19])
        p=command("replay",broken,"--out",tmp/"bad","--vector-only",code=1)
        require(not (tmp/"bad").exists(),"corrupt replay published")
        command("grow","--particles",0,"--out",tmp/"invalid",code=2)
        report["expected_rejections"]=["invalid parent","outside printing area","duplicate","step bound",
                                       "nonempty destination","truncated archive","zero target","swapped seed mask",
                                       "launch attachment mismatch","early timeout"]
        report["partial_exit"]=2
        report["rerendered_pigment_scores"]=2
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    run()
