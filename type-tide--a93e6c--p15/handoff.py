"""Inspect the key-to-salt shot on decoded film. Optionally compare a V1 master."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from make import FILM, ROOT, decode, font

TIMES=[19.75,20.875,21.375,21.875,22.375,22.75,23.125,24.25]

def measure(path):
    stills=[decode(path,t) for t in TIMES]
    # These pixel windows come from the fixed camera, independently of the score.
    # At 19.75 isolate the bright copper, distinguishable from the darker shaft.
    a=np.asarray(stills[0].resize((320,180),Image.Resampling.LANCZOS)).astype(int)
    k=a[132:148,225:240]
    visible=int(np.count_nonzero((k[:,:,0]>190)&(k[:,:,0]-k[:,:,2]>70)))
    above=[]
    tips=[]
    for im in stills[2:5]:
        a=np.asarray(im).astype(int)
        top=a[100:336,530:860]
        above.append(int(np.count_nonzero((top[:,:,0]>190)&(top[:,:,1]>170))))
        k=a[315:452,650:755]
        row=np.where((k[:,:,0]>203)&(k[:,:,1]>118))[0]
        tips.append(315+int(row.min()) if len(row) else None)
    return stills,{"key_copper_pixels_at_320px":visible,
        "bright_pixels_above_point_before_contact":above,"leading_tip_y":tips}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--previous",type=Path,help="Original V1 master to include in the contact proof")
    p.add_argument("--output",type=Path,help="Write a time-matched proof sheet here")
    args=p.parse_args()
    versions=([("V1",args.previous)] if args.previous else [])+[("V3",FILM)]
    sheet=Image.new("RGB",(4*234+12,len(versions)*2*157+32),"#ece1c6")
    d=ImageDraw.Draw(sheet)
    d.text((8,5),"KEY TO SALT     /     same camera crop, same time",font=font(16),fill="#183138",anchor="lt")
    results={}
    for v,(label,path) in enumerate(versions):
        stills,results[label]=measure(path)
        for i,(t,im) in enumerate(zip(TIMES,stills)):
            # A fixed rectangular crop preserves camera position, so the eye can
            # check world positions directly between versions.
            shot=im.crop((455,197,921,467)).resize((228,132),Image.Resampling.LANCZOS)
            x=8+(i%4)*234
            y=30+(v*2+i//4)*157
            sheet.paste(shot,(x,y))
            d.text((x,y+133),f"{label}   /   {t:.3f} s",font=font(13),fill="#183138",anchor="lt")
    if args.output:
        sheet.save(args.output,quality=90,subsampling=0)
    new=results["V3"]
    assert min(new["leading_tip_y"])>335
    assert np.all(np.diff(new["leading_tip_y"])<-10),new
    assert new["bright_pixels_above_point_before_contact"]==[0,0,0],new
    assert new["key_copper_pixels_at_320px"]>=10,new
    if args.previous:
        assert results["V1"]["bright_pixels_above_point_before_contact"][0]>0
        assert new["key_copper_pixels_at_320px"]>results["V1"]["key_copper_pixels_at_320px"]
    print(json.dumps(results,indent=2))

if __name__=="__main__":
    main()
