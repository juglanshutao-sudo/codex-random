"""Replay the handoff through its CLI. Temporary files disappear after each run."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import pikepdf
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
CTRL=ROOT/"samples/control"
REAL=ROOT/"samples/openprinting"

def run_checks(tmp):
    def invoke(label,source=CTRL/"two-inks.pdf",job=CTRL/"job.json",rc=0,extra=(),env=None,options=()):
        out=tmp/label
        cmd=[sys.executable,*options,str(ROOT/"witness.py"),str(source),str(job),"--out",str(out),*extra]
        proc=subprocess.run(cmd,capture_output=True,text=True,env=env)
        message=(proc.stdout or proc.stderr).strip().replace(str(tmp)+"/","")
        assert proc.returncode==rc,(label,proc.returncode,message)
        print(f"{label:<20} exit={proc.returncode}  {message}")
        return (json.loads((out/"receipt.json").read_text()),out) if (out/"receipt.json").exists() else (None,out)
    def rules(report,state):
        return {c["rule"] for c in report["checks"] if c["state"]==state}
    baseline,folder=invoke("control")
    assert baseline["counts"]=={"pass":11}
    found={p["ink"]:p for c in baseline["checks"] if c["rule"]=="ink.rendered" for p in c["evidence"]["plates"]}
    expected={"Amber":[0,255,0,128],"Violet":[255,0,0,192]}
    # Samples are native TIFF (0 solid, 255 paper). Four PDF rectangles have a known center.
    for name,plate in found.items():
        target=expected.get(name,[255]*4)
        with Image.open(folder/plate["file"]) as im:
            observed=[im.getpixel((x,80)) for x in (42,92,142,192)]
            assert all(abs(a-b)<=1 for a,b in zip(target,observed)),(name,target,observed)
            assert im.size==(240,160)
        print(f"  TIFF {name:<8} expected={target} observed={observed}")
    assert set(found)=={"Amber","Violet","Cyan","Magenta","Yellow","Black"}
    topology=next(c for c in baseline["checks"] if c["rule"]=="ink.declared")["evidence"]
    assert {t["context"] for t in topology["declared"]["Violet"]}=={"page/Marks"}
    box=next(c for c in baseline["checks"] if c["rule"]=="box.bounds")["evidence"]["boxes"]
    assert box["MediaBox"]["origin"]=="inherited" and box["CropBox"]["origin"]=="default:MediaBox"

    for variant,required in [("missing-bleed",{"box.bleed"}),("unembedded",{"font.program"}),
                             ("case-split",{"ink.declared","ink.rendered"})]:
        report,_=invoke(variant,CTRL/(variant+".pdf"),rc=1)
        assert rules(report,"fail")==required,(variant,report)
        print("  held rules:",sorted(required))
        if variant=="case-split":
            assert next(c for c in report["checks"] if c["rule"]=="ink.rendered")["evidence"]["unexpected"]==["amber"]
    report,_=invoke("rotate-userunit",CTRL/"rotated-unit.pdf",CTRL/"rotated-job.json")
    geo=next(c["evidence"] for c in report["checks"] if c["rule"]=="job.trim")
    assert geo["rotation"]==90 and geo["user_unit"]==2
    real,out=invoke("openprinting",REAL/"a4-portrait-vector-color.pdf",REAL/"job.json",rc=1)
    assert rules(real,"fail")=={"pdfx.xmp","intent.cmyk","box.trim","box.bleed"}
    assert rules(real,"unknown")=={"content.coverage"} and real["input"]["pages"]==1
    assert sum(c["rule"]=="font.program" and c["state"]=="pass" for c in real["checks"])==4
    plates=list(csv.DictReader((out/"inks.csv").open()))
    assert len(plates)==4 and all(int(row["marked_pixels"])>0 for row in plates)
    report,_=invoke("no-render",extra=["--pages","none"],rc=1)
    assert rules(report,"unknown")=={"ink.rendered"}
    report,_=invoke("no-gs",env={**os.environ,"PATH":str(tmp/"no-binaries")},rc=1)
    assert "Ghostscript gs is unavailable" in report["checks"][-1]["evidence"]["reason"]
    _,out=invoke("no-parser",options=["-S"],rc=3)
    assert not out.exists()
    merged=tmp/"multi.pdf"
    with pikepdf.open(CTRL/"two-inks.pdf") as pdf:
        pdf.pages.append(pdf.pages[0])
        pdf.save(merged)
    job=json.loads((CTRL/"job.json").read_text())
    job["pages"]=2
    jp=tmp/"multi.json"
    jp.write_text(json.dumps(job))
    report,where=invoke("selected-page",merged,jp,extra=["--pages","2"],rc=1)
    render=[(c["page"],c["state"]) for c in report["checks"] if c["rule"]=="ink.rendered"]
    assert render==[(1,"unknown"),(2,"pass")] and (where/"page-0002").is_dir() and not (where/"page-0001").exists()
    with pikepdf.open(CTRL/"two-inks.pdf") as pdf:
        pdf.save(tmp/"locked.pdf",encryption=pikepdf.Encryption(owner="owner",user="user",R=6))
    for label,src in [("locked",tmp/"locked.pdf"),("absent",tmp/"absent.pdf")]:
        _,out=invoke(label,src,rc=2)
        assert not out.exists()
    (tmp/"broken.pdf").write_bytes(b"%PDF-1.7\nbroken")
    _,out=invoke("broken",tmp/"broken.pdf",rc=2)
    assert not out.exists()
    _,out=invoke("bad-page",extra=["--pages","0"],rc=2)
    assert not out.exists()
    invoke("control",rc=2)
    print("All object, plate-pixel, actual-sample and error-path assertions passed.")

if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        run_checks(Path(tmp))
