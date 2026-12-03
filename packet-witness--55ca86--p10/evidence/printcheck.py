"""Read geometry and original ink from the six-page PDF, then replay physical alignment."""
from pathlib import Path
import json
import fitz
from PIL import Image
root=Path(__file__).resolve().parents[1]
demo=root/"demo"/"V3"
doc=fitz.open(demo/"dossier.pdf")
assert len(doc)==6
mm=lambda pt:pt*25.4/72
to_pt=lambda v:v*72/25.4
def size(rect):
    return mm(rect.width),mm(rect.height)
canvas=Image.new("RGB",(1000,930),"#e3e3d5")
for i,page in enumerate(doc):
    assert max(abs(v-n) for v,n in zip(size(page.rect),(210,297)))<.4
    print("page",i+1,"mm",tuple(round(n,2) for n in size(page.rect)),"characters",len(page.get_text()))
    assert f"{i+1:02}" in page.get_text()
    px=page.get_pixmap(matrix=fitz.Matrix(1.1,1.1))
    im=Image.frombytes("RGB",[px.width,px.height],px.samples)
    im.thumbnail((322,455));canvas.paste(im,(4+333*(i%3),4+465*(i//3)))
canvas.save(demo/"print-spread.png")
def match(drawings,dimensions,tolerance=.04):
    options=[d for d in drawings if all(abs(a-b)<tolerance for a,b in zip(size(d["rect"]),dimensions))]
    assert len(options)==1, (dimensions,len(options))
    return options[0]["rect"]
for sizes in [(149.76,59.76),(79.76,79.76)]:
    print("original stock outline",size(match(doc[0].get_drawings(),sizes)))
drawings=doc[4].get_drawings()
sheet=match(drawings,(149.75,59.75))
left,top=sheet.x0-to_pt(.125),sheet.y0-to_pt(.125)
slots=[d['rect'] for d in drawings if d["type"]=="s" and d["rect"].width<.01 and abs(mm(d["rect"].height)-10)<.02]
flat_x=sorted(round(mm(r.x0-left),2) for r in slots)
assert flat_x==[15,35,65,85,115,135],flat_x
assert all(abs(mm(r.y0-top)-28)<.02 for r in slots)
for x in (65,85):
    folded=sorted(round((100-v if v<50 else 200-v if v>100 else v),2) for v in flat_x)
    assert folded.count(x)==3
band=match(drawings,(46,8));hole=match(drawings,(4,4))
offset=mm((hole.x0+hole.x1)/2-band.x0)
assert abs(offset-28)<.02
marks={}
for d in drawings:
    col=d.get('color')
    if col and col[0]>.5 and col[1]<.5:
        r=d["rect"]; cx=mm((r.x0+r.x1)/2-left);cy=mm((r.y0+r.y1)/2-top)
        assert abs(cy-33)<.02 and abs(cx-round(cx))<.02
        marks[round(cx)]="○" if d["items"][0][0]=="c" else "△"
routes=[]
for h in ["LR","RL"]:
    for direction,sense in [("E",1),("W",-1)]:
        world=round(75+sense*(offset-mm(band.width)/2))
        original=200-world if h=="LR" else 100-world
        routes.append([h+direction,world,original,marks[original]])
assert routes==[["LRE",80,120,"○"],["LRW",70,130,"△"],["RLE",80,20,"△"],["RLW",70,30,"○"]]
print(json.dumps({"six_cut_lines_mm":flat_x,"band_mm":size(band),"window_mm":size(hole),"window_offset_mm":offset,"red_path_marks_mm":marks,"recovered_routes":routes},ensure_ascii=False,indent=2))
