"""Independently render the visible plate, in page/read order, without using map.json or author extraction."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, math, subprocess, sys
import fitz
import numpy as np
from PIL import Image
ROOT=next(Path(__file__).resolve().parents[6].glob("fan-edge-triptych--*"))
def main():
    with fitz.open(ROOT/"edition/leaves.pdf") as doc, TemporaryDirectory() as tmp:
        assert len(doc)==9
        views=[[],[],[]]
        for page in doc:
            # Locate painted facets in reading order on the physical paper.
            imgs=sorted(page.get_image_info(),key=lambda a:(round(a["bbox"][1]),a["bbox"][0]))
            assert len(imgs)==4
            for img in imgs:
                a,b,c,d=img["bbox"]; assert abs((c-a)*25.4/72-132)<.01
                assert abs((d-b)*25.4/72-2.8)<.01
                for group,(u,v,h) in enumerate([(0,1,10),(1,1.8,8),(1.8,2.8,10)]):
                    clip=fitz.Rect(a,b+(d-b)*u/2.8,c,b+(d-b)*v/2.8)
                    scale=8
                    pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=clip,alpha=False)
                    patch=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
                    bounds=(max(0,clip.x0*scale-pix.x),max(0,clip.y0*scale-pix.y),min(pix.width,clip.x1*scale-pix.x),min(pix.height,clip.y1*scale-pix.y))
                    views[group].append(np.asarray(patch.resize((1320,h),Image.Resampling.BOX,box=bounds)))
        for sl,fan in zip(views,[1,0,-1]):
            raw=np.concatenate(sl)
            path=Path(tmp)/f"view{fan}.png"
            subprocess.run([sys.executable,"-B","run.py","view","--fan",str(fan),"--output",str(path)],cwd=ROOT,check=True)
            ref=np.asarray(Image.open(path)); diff=np.mean(np.abs(raw.astype(float)-ref))
            print("fan",fan,"36 painted strips",raw.shape,"mean channel difference / 255",round(diff,3))
            assert diff<6
        intermediate=Path(tmp)/"half.png"
        subprocess.run([sys.executable,"-B","run.py","view","--fan","-.6","--angle","-54","--output",str(intermediate)],cwd=ROOT,check=True)
        expected=round(36*10*(.6*math.sin(math.radians(54))+.8*math.cos(math.radians(54))))
        actual=Image.open(intermediate).size
        assert actual==(1320,expected)
        print("intermediate",actual,"matches specified projection")
        fail=subprocess.run([sys.executable,"-B","run.py","view","--fan","-.6","--angle","54","--output",str(intermediate)],cwd=ROOT,capture_output=True)
        assert fail.returncode
        print("opposing angle:",fail.stderr.decode().strip())
        with Image.open(ROOT/"edition"/"fan.gif") as gif: print("animation frames",gif.n_frames); assert gif.n_frames>25
main()
