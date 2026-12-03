"""Check physical PDF output using an independent MuPDF rasterizer and Pillow."""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
MM=72/25.4
DENSITY=4


def inspect(folder,image,save):
    job=json.loads((folder/"manifest.json").read_text())
    expected=np.asarray(Image.open(image).convert("RGB"))
    h,w=expected.shape[:2]
    assert [w,h]==job["image_px"]
    artw,arth=job["art_mm"]
    assert abs(arth-artw*h/w)<1e-8
    left,top=job["image_origin_on_page_mm"]
    pwidth,pheight=job["paper_mm"]
    pcs={}
    yy,xx=np.mgrid[:h,:w]
    wx,wy=(xx+.5)*artw/w,(yy+.5)*arth/h
    cover=np.zeros((h,w),np.int16)
    stitched=np.zeros_like(expected)
    pairdiff=[]
    mark_count=0
    with fitz.open(folder/"tiles.pdf") as pdf:
        assert len(pdf)==len(job["tiles"])
        for tile,page in zip(job["tiles"],pdf):
            assert np.allclose([page.rect.width/MM,page.rect.height/MM],[pwidth,pheight],atol=.0002)
            assert tile["id"] in page.get_text()
            pix=page.get_pixmap(matrix=fitz.Matrix(DENSITY/MM,DENSITY/MM),alpha=False)
            rgb=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.width,3))
            pcs[tile["id"]]=rgb
            assert np.min(rgb[0])==255 and np.min(rgb[:,0])==255
            x0,y0,x1,y1=tile["crop"]
            owned=(wx>=x0)&(wx<x1)&(wy>=y0)&(wy<y1)
            # Check every source pixel center, including the final row and column.
            crop=rgb[((top+wy[owned]-y0)*DENSITY).astype(int),
                     ((left+wx[owned]-x0)*DENSITY).astype(int)]
            stitched[owned]=crop
            cover[owned]+=1
            for idx in tile["marks"]:
                for x,y in job["seams"][idx]["points_mm"]:
                    px,py=round((left+x-x0)*DENSITY),round((top+y-y0)*DENSITY)
                    spot=rgb[py-2:py+3,px-2:px+3].astype(int)
                    assert np.any((spot[:,:,0]-spot[:,:,1])>45)
                    mark_count+=1
    assert cover.min()>=1
    for seam in job["seams"]:
        ids=seam["tiles"]
        ts=[next(t for t in job["tiles"] if t["id"]==k) for k in ids]
        a,b=[t["crop"] for t in ts]
        axis="xy".index(seam["axis"])
        assert abs(a[axis+2]-b[axis]-job["overlap_mm"])<1e-8
        owned=(wx>max(a[0],b[0])+.6)&(wx<min(a[2],b[2])-.6)&(wy>max(a[1],b[1])+.6)&(wy<min(a[3],b[3])-.6)
        if not owned.any():
            continue
        copies=[pcs[t["id"]][((top+wy[owned]-t["crop"][1])*DENSITY).astype(int),
                            ((left+wx[owned]-t["crop"][0])*DENSITY).astype(int)].astype(int) for t in ts]
        pairdiff.append(float(np.abs(copies[0]-copies[1]).mean()))
    mean=float(np.abs(stitched.astype(int)-expected.astype(int)).mean())
    assert mean<9 and max(pairdiff,default=0)<10
    with fitz.open(folder/"assembly.pdf") as pdf:
        assert len(pdf)==1 and "100 mm" in pdf[0].get_text()
        # Measure the actual horizontal ruler vector independently from its label.
        lengths=[abs(i[2].x-i[1].x)/MM for d in pdf[0].get_drawings() for i in d["items"]
                 if i[0]=="l" and abs(i[1].y-i[2].y)<.0001]
        assert min(abs(v-100) for v in lengths)<.001
    if save:
        Image.fromarray(stitched).save(save)
    return {"sheets":len(pcs),"paper_mm":job["paper_mm"],"orientation":job["orientation"],
            "pixels_checked":w*h,"uncovered":int((cover==0).sum()),"seams":len(job["seams"]),
            "printed_registration_crosses":mark_count,"mean_abs_rgb_error":round(mean,4),
            "overlap_pair_mae":[round(i,4) for i in pairdiff],"coverage_histogram":dict(sorted(Counter(cover.flatten().tolist()).items()))}


def run_cli(source,folder,args):
    return subprocess.run([sys.executable,str(ROOT/"poster.py"),str(source),"--out",str(folder),*args],
                          capture_output=True,text=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--stitched",type=Path)
    opts=parser.parse_args()
    with tempfile.TemporaryDirectory() as stage:
        root=Path(stage)
        im=ROOT/"examples/wave-field.png"
        base=["--width","460","--margins","7","9","12","10"]
        out=root/"full"
        result=run_cli(im,out,base)
        assert result.returncode==0,result.stderr
        report=inspect(out,im,opts.stitched)
        cases=[("exact",["--width","184","--orientation","portrait"],1,1),
               ("slight oversize",["--width","184.000001","--orientation","portrait"],2,1),
               ("one row zero overlap",["--width","280","--overlap","0","--orientation","portrait"],2,1),
               ("auto landscape",base,2,2)]
        for name,params,c,r in cases:
            folder=root/name
            cmd=run_cli(im,folder,params)
            assert cmd.returncode==0,cmd.stderr
            doc=json.loads((folder/"manifest.json").read_text())
            assert (doc["columns"],doc["rows"])==(c,r),(name,doc)
        for bad in (["--width","nan"],["--width","400","--overlap","500"],["--width","99999"]):
            assert run_cli(im,root/"invalid",bad).returncode!=0
            assert not (root/"invalid").exists()
        assert run_cli(im,out,base).returncode!=0
        print(json.dumps({"full_job":report,"cases":[s[0] for s in cases],"bad_requests_rejected":3,
                          "overwrite_rejected":True},indent=2))

if __name__=="__main__":
    main()
