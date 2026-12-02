"""Inspect saved PDFs, render proofs and reconstruct the two folded reading paths."""
import hashlib
import json
from pathlib import Path
import re
import pymupdf as pdf
from PIL import Image, ImageOps, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT/"book"; OUT=ROOT/"evidence"
STORY=json.loads((BOOK/"story.json").read_text())
W,H=841.88976/2,595.2756


def raster(page,scale=1):
    pix=page.get_pixmap(matrix=pdf.Matrix(scale,scale),alpha=False)
    return Image.frombytes("RGB",(pix.width,pix.height),pix.samples)


def tidy(s):
    return "".join(s.split())


def rows(p):
    return [(ln,sp["text"]) for blk in p.get_text("dict")["blocks"] if "lines" in blk
            for ln in blk["lines"] for sp in ln["spans"]]


def sheet(images,cols,path):
    sw,sh=images[0].size
    out=Image.new("RGB",(cols*(sw+10)+10,((len(images)+cols-1)//cols)*(sh+10)+10),"#dce1df")
    for i,im in enumerate(images):out.paste(im,((i%cols)*(sw+10)+10,(i//cols)*(sh+10)+10))
    out.save(OUT/path,optimize=True)


def run():
    OUT.mkdir(exist_ok=True)
    physical={s:i+1 for i,s in enumerate([f"N / {k:02d}" for k in range(6)]+[f"D / {k:02d}" for k in reversed(range(6))])}
    with pdf.open(BOOK/"reader.pdf") as reader, pdf.open(BOOK/"three-sheets.pdf") as press:
        assert len(reader)==13 and len(press)==6
        assert [r[2] for r in reader.get_toc()]==[1,7,13]
        alltext=(BOOK/"full-text.txt").read_text()
        fcheck={}
        for i,p in enumerate(reader):
            if i==12:continue
            v=STORY["voices"][i//6];k=i%6
            t=tidy(p.get_text())
            assert all(ln["dir"][0]>.999 for ln,_ in rows(p))
            assert "\ufffd" not in t
            expected=([v["cover"],v["opening"]] if k==0 else [v["pages"][k-1][field] for field in ("title","body","caption")])
            for e in expected:assert tidy(e) in t and e in alltext,(i,e,t)
            if k:assert v["pages"][k-1]["alt"] in alltext
            for f in p.get_fonts():
                if f[2]!="Type0":continue
                b=reader.extract_font(f[0])[-1]
                assert b
                fcheck[f[3]]=len(b)
        assert fcheck
        faces=[]
        for p in press:
            assert abs(p.rect.width-2*W)<.02 and abs(p.rect.height-H)<.02
            labels=[]
            for ln,tx in rows(p):
                if tx not in physical:continue
                n=physical[tx];direction=round(ln["dir"][0])
                assert direction==(1 if n<7 else -1)
                labels.append((ln["bbox"][0],n))
            assert len(labels)==2
            faces.append([n for _,n in sorted(labels)])
        assert faces==[[12,1],[2,11],[10,3],[4,9],[8,5],[6,7]]
        inward=[face[1-i%2] for i,face in enumerate(faces)]
        outward=[face[i%2] for i,face in reversed(list(enumerate(faces)))]
        assert inward+outward==list(range(1,13))
        # Red artwork, sampled on both sides of the physical fold.
        im=raster(press[-1],2);cx=round(W*2);cy=round(H)
        seam=[]
        for x in range(cx-12,cx+13):
            ys=[y for y in range(cy-7,cy+8) if (lambda rgb: rgb[0]-rgb[1]>65)(im.getpixel((x,y)))]
            assert ys,(x,cy)
            seam.append((min(ys)+max(ys))/2)
        assert max(seam)-min(seam)<=1
        im.save(OUT/"fold-centre.png",optimize=True)
        sec=[]
        for p in list(reader)[:12]:
            im=raster(p,.63);sec.append(im)
        sheet(sec,4,"reader-contact.png")
        sheet([raster(p,.51) for p in press],2,"press-contact.png")
        raster(reader[0],1.28).save(OUT/"night-cover.png",optimize=True)
        raster(reader[12],1.12).save(OUT/"screen-centre.png",optimize=True)
        shade=[]
        for p in press:
            gray=ImageOps.grayscale(raster(p,.7)); hist=gray.histogram()
            shade.append(round(sum((255-i)*count for i,count in enumerate(hist))/255/sum(hist),4))
        report={"pdf_pages":{"screen":len(reader),"press":len(press)},"fonts_embedded_bytes":fcheck,
                "measured_sheet_faces":faces,"fold_reconstructed":inward+outward,
                "centerline_pixel_delta_at_144dpi":max(seam)-min(seam),"sheet_mean_darkness_fraction":shade,
                "screen_toc_start_pages":[1,7,13],"screen_orientation":"all 12 folios upright","story_pages_checked":10,
                "text_alternative":"two cover paragraphs, 10 narratives, captions and descriptions, joint spread",
                "simulation_limit":"No physical duplex printer or readers with assistive technology tested.",
                "sha256":{name:hashlib.sha256((BOOK/name).read_bytes()).hexdigest() for name in ("reader.pdf","three-sheets.pdf","full-text.txt")}}
        (OUT/"verification.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
        print(json.dumps(report,ensure_ascii=False))

if __name__=="__main__":
    run()
