"""Read rendered PDF pages back, check printable rules, retain image contact sheet."""
import fitz
from PIL import Image,ImageOps
from pathlib import Path
root=Path(__file__).resolve().parents[1]
doc=fitz.open(root/"demo/dossier.pdf")
assert len(doc)==4
canvas=Image.new("RGB",(1300,470),"#e3e3d5")
for index,page in enumerate(doc):
    mm=lambda pt:round(pt*25.4/72,2)
    text=page.get_text()
    assert all(abs(mm(v)-std)<.4 for v,std in zip(page.rect.br,(210,297)))
    print("page",index+1,mm(page.rect.width),mm(page.rect.height),"characters",len(text))
    assert "0"+str(index+1) in text
    px=page.get_pixmap(matrix=fitz.Matrix(1.2,1.2))
    im=Image.frombytes("RGB",[px.width,px.height],px.samples)
    im.thumbnail((315,450))
    canvas.paste(im,(5+325*index,8))
    if index==0:
        sizes=[(mm(v['rect'].width),mm(v['rect'].height)) for v in page.get_drawings()]
        for target in [(150,60),(80,80)]:
            match=min(sizes,key=lambda z:sum(abs(i-j) for i,j in zip(target,z)))
            assert max(abs(i-j) for i,j in zip(match,target))<.6
            print("outline (mm)",match)
canvas.save(root/"demo/print-spread.png")
for n in ('desktop','touch'):
    im=Image.open(root/'demo'/(n+'.png'))
    print(n,im.size)
    im.thumbnail((760,700));im.save('/tmp/p10-'+n+'.png')
