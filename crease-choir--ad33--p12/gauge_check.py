"""Read the blue 1 mm gauge from the final PDF after simulated folding."""
from functools import lru_cache
from itertools import product
import json

import fitz
from PIL import Image,ImageDraw

from seam_check import ROOT,FOLDER,PPM,raster

def run():
    with fitz.open(ROOT/"river-book.pdf") as pdf:
        front,back=map(raster,pdf)
    opened=front.crop((0,149*PPM,210*PPM,223*PPM))
    closed=back.crop((0,223*PPM,210*PPM,297*PPM)).rotate(180)
    @lru_cache(None)
    def read(cut,side,face,dx,dy):
        cx=(cut-dx)*PPM
        cy=round((165-149-dy)*PPM)
        left=cx if side else cx-9*PPM
        image=(closed if face=="0" else opened).crop((left,cy-8*PPM,left+9*PPM,cy+8*PPM))
        spans=[]
        for y in range(image.height):
            blues=0
            for r,g,b in image.crop((0,y,image.width,y+1)).get_flattened_data():
                if (r-55)**2+(g-84)**2+(b-107)**2<27**2:
                    blues+=1
            if blues:
                if spans and spans[-1][-1][0]==y-1:spans[-1].append((y,blues))
                else:spans.append([(y,blues)])
        assert len(spans)==(1 if side else 7),(cut,side,face,dx,dy,len(spans))
        center=spans[0 if side else 3]
        if not side:
            # The zero line must be distinguishable from its shorter neighbours.
            assert max(n for _,n in center)>max(n for _,n in spans[2])+8
        return sum(y*n for y,n in center)/sum(n for _,n in center)/PPM,image
    observations=[]
    gallery=Image.new("RGB",(4*18*PPM,16*PPM+24),"#e7e0c9")
    for cut in (70,140):
        for pair in ("00","01","10","11"):
            offsets=(-2,0,2) if "0" in pair else (0,)
            folds=[(-.5,0,.5) if face=="0" else (0,) for face in pair]
            for dx,dy in product(offsets,repeat=2):
                for hinges in product(*folds):
                    shifts=[(dx,dy+2*hinge) if face=="0" else (0,0) for face,hinge in zip(pair,hinges)]
                    (left,_),(right,_)=tuple(read(cut,j,face,*shifts[j]) for j,face in enumerate(pair))
                    target=shifts[1][1]-shifts[0][1]
                    observed=right-left
                    observations.append(dict(cut=cut,pair=pair,dx=dx,dy=dy,hinges=hinges,
                        expected_mm=target,measured_mm=round(observed,3),error_mm=round(abs(target-observed),3)))
    for i,dy in enumerate((-3,-1,0,3)):
        _,left=read(70,0,"1",0,0)
        _,right=read(70,1,"0",2,dy)
        gallery.paste(left,(i*18*PPM,24));gallery.paste(right,(i*18*PPM+9*PPM,24))
        ImageDraw.Draw(gallery).text((i*18*PPM+3,4),f"{dy:+} mm",fill="#243c34")
    maximum=max(o["error_mm"] for o in observations)
    summary={"trials":len(observations),"max_error_mm":maximum,"px_per_mm":PPM}
    FOLDER.mkdir(exist_ok=True)
    (FOLDER/"gauge.json").write_text(json.dumps({"summary":summary,"observations":observations},separators=(",",":"))+"\n")
    gallery.save(FOLDER/"gauge-readings.png")
    print(summary)
    assert maximum<.3
    return summary

if __name__=="__main__":
    run()
