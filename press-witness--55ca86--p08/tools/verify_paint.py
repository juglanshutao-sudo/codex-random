"""Verify V3 through fresh CLI receipts, raw separations, color-source CSV and Poppler."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
def run(root,label,pdf,job,expected):
    where=root/label
    proc=subprocess.run([sys.executable,"-B",str(ROOT/"witness.py"),str(pdf),str(job),"--out",str(where)],capture_output=True,text=True)
    assert proc.returncode==expected,(label,proc.stdout,proc.stderr)
    receipt=json.loads((where/"receipt.json").read_text())
    with (where/"paint-sources.csv").open() as f:
        sources=list(csv.DictReader(f))
    plates=next(c for c in receipt["checks"] if c["rule"]=="ink.rendered")["evidence"]["plates"]
    for plate in plates:
        with Image.open(where/plate["file"]) as image:
            assert sum(image.histogram()[:255])==plate["marked_pixels"]
    print(label,receipt["disposition"],dict(receipt["counts"]))
    return where,receipt,sources,plates

def main(tmp):
    real=ROOT/"samples/openprinting/a4-portrait-vector-color.pdf"
    where,r,src,plates=run(tmp,"openprinting",real,real.parent/"job.json",1)
    images=[s for s in src if s["kind"]=="image"]
    metadata=[(s["object"],s["family"],json.loads(s["detail"])) for s in images]
    assert metadata==[("8 0 R","DeviceGray",{"width":360,"height":360,"bits_per_component":1}),
                      ("25 0 R","DeviceRGB",{"width":384,"height":448,"bits_per_component":8})]
    # Poppler independently reads the embedded image objects rather than scraping our receipt.
    poppler=subprocess.check_output(["pdfimages","-list",str(real)],text=True).splitlines()[2:]
    for row,(ref,family,info) in zip(poppler,metadata,strict=True):
        page,index,kind,w,h,col,channels,bpc,enc,interp,obj,gen,*rest=row.split()
        assert kind=="image" and [int(w),int(h),int(bpc)]==[info["width"],info["height"],info["bits_per_component"]]
        assert family=={"gray":"DeviceGray","rgb":"DeviceRGB"}[col] and f"{obj} {gen} R"==ref
    sh=next(s for s in src if s["kind"]=="shading")
    assert (sh["context"],sh["object"],sh["family"])==("page/p7/Shading","7 0 R","DeviceRGB")
    assert json.loads(sh["detail"])["shading_type"]==2
    real_pixels={p["ink"]:p["marked_pixels"] for p in plates}
    assert real_pixels=={"Black":27760,"Cyan":113866,"Magenta":90441,"Yellow":110229}
    print("  Poppler agrees with images",metadata)
    print("  Shading",sh["context"],sh["object"],sh["detail"])
    print("  TIFF pixel totals",real_pixels)
    base=ROOT/"samples/paint"
    out,r,src,plates=run(tmp,"painted-spots",base/"image-pattern.pdf",base/"job.json",0)
    assert [(s["kind"],s["context"]) for s in src]==[("image","page/Photo"),("colored-tiling-pattern","page/Tile"),("shading","page/Tile/Grad/Shading")]
    assert json.loads(src[0]["color_space"])["colorants"]==["Image/Ruby"]
    assert json.loads(src[2]["color_space"])["colorants"]==["Shade Violet"]
    for plate in plates:
        with Image.open(out/plate["file"]) as img:
            ink=plate["ink"]
            centers=[img.getpixel((x,y)) for x,y in [(30,70),(50,70),(30,90),(50,90)]]
            grad=[img.getpixel((x,80)) for x in (82,100,118,122,140,158)]
            if ink=="Image/Ruby":
                assert centers==[0,255,127,0] and grad==[255]*6
                assert plate["marked_pixels"]==1200
            elif ink=="Shade Violet":
                assert centers==[255]*4 and grad[:3]==grad[3:] and grad[0]>220 and 110<grad[1]<145 and grad[2]<25
                assert plate["marked_pixels"]==3200
            else:
                assert plate["marked_pixels"]==0
            print(f"  {ink} TIFF marked={plate['marked_pixels']} image quadrants={centers} gradient={grad}")
    _,r,_,_=run(tmp,"forbidden-image-ink",base/"image-pattern.pdf",base/"hold-job.json",1)
    assert {c["rule"] for c in r["checks"] if c["state"]=="fail"}=={"ink.declared","ink.rendered"}
    _,r,src,_=run(tmp,"masked",base/"masked.pdf",base/"job.json",1)
    uncovered=next(c for c in r["checks"] if c["rule"]=="content.coverage")
    assert uncovered["state"]=="unknown" and any("image mask" in s["detail"] for s in src if s["kind"]=="uninspected")
    print("  mask boundary",uncovered["evidence"]["uninspected"])
    print("All actual-sample, object, CSV, plate and remaining-gap assertions passed.")

if __name__=="__main__":
    with TemporaryDirectory() as root:
        main(Path(root))
