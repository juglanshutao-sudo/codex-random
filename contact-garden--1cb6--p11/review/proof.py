"""Render and measure proofs. Usage: python3 review/proof.py --out ./my-proof"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from contact_garden import FAMILIES, PAPERS, plate, xml_doc

SVG="{http://www.w3.org/2000/svg}"


def render(xml,width,temp):
    src=temp/"proof.svg"
    png=temp/"proof.png"
    src.write_text(xml,encoding="utf-8")
    subprocess.run(["inkscape",str(src),"-w",str(width),"-o",str(png)],capture_output=True,check=True)
    with Image.open(png) as source:
        return source.convert("RGBA")


def face(size):
    try:
        return ImageFont.truetype("DejaVuSansMono.ttf",size)
    except OSError:
        return ImageFont.load_default()


def label(draw,xy,text):
    draw.text(xy,text,fill="#234153",font=face(14))


def mask_only(xml):
    root=ET.fromstring(xml)
    for item in list(root):
        if item.tag==SVG+"g" and not item.get("id","").endswith("-impression"):
            root.remove(item)
    return ET.tostring(root,encoding="unicode")


def main(out):
    out.mkdir(parents=True,exist_ok=True)
    coverage=[]
    seeds=["ebb-tide","winter inlet","漂沙"]
    archive=Image.new("RGB",(900,334),"#eae6d7")
    draw=ImageDraw.Draw(archive)
    with tempfile.TemporaryDirectory() as tempdir:
        temp=Path(tempdir)
        for j,seed in enumerate(seeds):
            for i,family in enumerate(FAMILIES):
                kind=("folio","wide","square")[(i+j)%3]
                w,h=PAPERS[kind]
                m,body=plate(seed,1,family,.70,kind,.75,.66)
                xml=xml_doc(w,h,body)
                alpha=render(mask_only(xml),240,temp).getchannel("A")
                lit=alpha.point(lambda a: 255 if a>=40 else 0)
                bbox=lit.getbbox()
                X,Y,R,B=bbox
                assert X>6 and Y>6 and R<alpha.width-6 and B<alpha.height-12,(seed,family,bbox)
                area=lit.histogram()[255]/(alpha.width*alpha.height)
                assert .008<area<.4,(seed,family,area)
                coverage.append(dict(seed=seed,family=family,paper=kind,bbox=bbox,
                                     alpha_coverage_pct=round(area*100,2),contour=m["contour_sha256"]))
            _,body=plate(seed,1,"lace",.70,"square",.75,.66)
            xml=xml_doc(*PAPERS["square"],body)
            thumb=render(xml,300,temp).convert("RGB")
            archive.paste(thumb,(j*300,0))
            label(draw,(j*300+12,308),f"SEED  {['ebb-tide','winter inlet','U+6F02 U+6C99'][j]}")
        assert len({r["contour"] for r in coverage})==9
        archive.save(out/"family-study.png",optimize=True)

        # Close-up of the two translucent laminae crossing on the second album page.
        proof=Image.new("RGB",(720,532),"#eae6d7")
        draw=ImageDraw.Draw(proof)
        raws={}
        for j,e in enumerate((.18,.90)):
            for k,p in enumerate((.05,.95)):
                m,body=plate("ebb-tide",2,"sail",e,"folio",.75,p)
                im=render(xml_doc(*PAPERS["folio"],body),1200,temp).convert("RGB")
                crop=im.crop((472,585,848,819)).resize((352,224),Image.Resampling.LANCZOS)
                proof.paste(crop,(k*360+4,j*266+3))
                label(draw,(k*360+10,j*266+235),f"EXPOSURE {e:.2f}    PRESSURE {p:.2f}")
                raws[e,p]=crop
        proof.save(out/"press-study.png",optimize=True)
        def mad(a,b):
            return round(sum(ImageStat.Stat(ImageChops.difference(raws[a],raws[b])).mean)/3,3)
        pressure=mad((.18,.05),(.18,.95))
        exposure=mad((.18,.95),(.90,.95))
        assert pressure>.5 and exposure>6
        print(json.dumps({"specimen_masks_240px":coverage,
                          "crop_1200px_mean_absolute_rgb_change":{"pressure":pressure,"exposure":exposure}},
                          ensure_ascii=False,indent=2))


if __name__=="__main__":
    options=argparse.ArgumentParser()
    options.add_argument("--out",required=True,type=Path)
    main(options.parse_args().out)
