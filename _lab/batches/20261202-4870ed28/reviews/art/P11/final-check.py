"""Inspect physical geometry and recalculate 48 registration boundaries independently."""
import csv, io, subprocess, sys
from pathlib import Path
import fitz,numpy as np
from PIL import Image
ROOT=next(Path(__file__).resolve().parents[6].glob("fan-edge-triptych--*"))
subprocess.run([sys.executable,"-Bu",str(Path(__file__).parent/"check.py")],check=True)
with fitz.open(ROOT/"edition/fold-guide.pdf") as doc:
    assert len(doc)==3
    pg=doc[2]; dims=[tuple(round(v*25.4/72,3) for v in p["rect"]) for p in pg.get_drawings()]
    bars=[r for r in dims if abs(r[2]-r[0]-132)<.01 and 0<r[3]-r[1]<2]
    assert [round(r[3]-r[1],2) for r in bars]==[1,.8,1]
    lines=[(round(x1-x,2),round(y1-y,2)) for x,y,x1,y1 in dims]
    assert (50,0) in lines and (0,20) in lines
    print("3-page manual, independent vector dimensions: 50mm and 20mm check rulers, coupon 132mm x (1.0+0.8+1.0)mm")
with fitz.open(ROOT/"edition/leaves.pdf") as doc:
    strips=[]
    for pg in doc:
        for im in sorted(pg.get_image_info(xrefs=True),key=lambda o:(round(o["bbox"][1]),o["bbox"][0])):
            data=doc.extract_image(im['xref'])['image']
            strips.append(np.array(Image.open(io.BytesIO(data)).convert('RGB')))
    raw=np.stack(strips);assert raw.shape==(36,56,1320,3)
def reconstruct(name,delta,alternating):
    start,stop={"recto":(0,20),"edge":(20,36),"verso":(36,56)}[name]
    views=[]
    for i,leaf in enumerate(raw):
        ix=np.arange(start,stop)+round(delta*20)*(-1 if alternating and i%2 else 1)
        tile=np.full((stop-start,1320,3),255,dtype=np.uint8);valid=(ix>=0)&(ix<56);tile[valid]=leaf[ix[valid]]
        views.append(np.array(Image.fromarray(tile).resize((1320,(stop-start)//2),Image.Resampling.LANCZOS)))
    return np.concatenate(views)
ideal={name:reconstruct(name,0,False) for name in ('recto','edge','verso')}
largest=0
with (ROOT/'evidence/registration.csv').open() as f:
    records=list(csv.DictReader(f));assert len(records)==48
    for row in records:
        name=row['scene'];delta=float(row['offset_mm']); alt=row['pattern']=='alternating'
        check=reconstruct(name,delta,alt)
        mae=np.mean(np.abs(check.astype(int)-ideal[name]))
        diff=abs(mae-float(row['rgb_mae_0_to_255']))
        largest=max(largest,diff)
        assert diff<.00051,(row,diff)
        width=.8 if name=='edge' else 1.
        assert abs(min(1,abs(delta)/width)-float(row['geometric_fraction_outside_own_ink']))<.00005
        if not alt and (delta,name) in [(-1.,'recto'),(1.,'verso')]:
            assert np.all(check==255)
print("48 independent raster-shift cases; max deviation from 3-decimal CSV:",round(largest,6))
print("closed edge contamination at 0.20mm/0.80mm: 25%/100%; outer face entirely white at +/-1.00mm")
