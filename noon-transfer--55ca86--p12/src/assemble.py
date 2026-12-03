"""Digitally cut and rotate the exact outlines exported on page 4."""
import math
from pathlib import Path
import fitz
from PIL import Image, ImageDraw
from rail import ROOT

PT_PER_MM=72/25.4


def mm(points):
    return round(points/PT_PER_MM,3)


def make_montage(pdf,output):
    doc=fitz.open(pdf)
    page=doc[3]
    paths=page.get_drawings()
    pieces=[]
    angles=[]
    measures={}
    for name, target in [('base',102),('rotor',76)]:
        outlines=[d["rect"] for d in paths if abs(mm(d["rect"].width)-target)<.2
                  and abs(mm(d["rect"].height)-target)<.2]
        assert len(outlines)==1
        rect=outlines[0]
        measures[name+"_mm"]=mm(rect.width)
        box=fitz.Rect(rect.x0-1,rect.y0-1,rect.x1+1,rect.y1+1)
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),clip=box,alpha=False)
        piece=Image.frombytes('RGB',(pix.width,pix.height),pix.samples).convert("RGBA")
        mask=Image.new("L",piece.size,0)
        ImageDraw.Draw(mask).ellipse((1,1,piece.width-2,piece.height-2),fill=255)
        piece.putalpha(mask)
        pieces.append(piece)
        # Index minute ticks from actual radial line segments in the PDF.
        cx=(rect.x0+rect.x1)/2
        cy=(rect.y0+rect.y1)/2
        ticks=[]
        for d in paths:
            if len(d['items'])!=1 or d['items'][0][0]!='l':
                continue
            _,a,b=d['items'][0]
            radius = math.hypot(b.x-cx,b.y-cy)
            if abs(radius-(rect.width/2-1.5*PT_PER_MM))<.12:
                ticks.append(math.degrees(math.atan2(b.x-cx,cy-b.y))%360)
        assert len(ticks)==60, (name,len(ticks))
        angles.append({round(deg/6)%60:deg for deg in ticks})
    bars=[d['items'][0] for d in paths if len(d['items'])==3 and
          d['items'][0][0]=='l' and abs(mm(d['rect'].width)-50)<.1]
    assert len(bars)==1
    _,a,b=bars[0]
    measures['scale_bar_mm']=mm(abs(b.x-a.x))
    base,inner=pieces
    canvas=Image.new('RGB',(base.width*2+36,base.height+20),'white')
    checks=[]
    for i,(offset,local,expected) in enumerate([(-8,48,56),(10,20,10)]):
        local_angle=angles[1][local]-6*offset
        rail_angle=angles[0][expected]
        error=abs((local_angle-rail_angle+180)%360-180)
        assert error<.02
        checks.append({"offset":offset,"local_minute":local,"rail_minute":expected,
                       "angular_error_degrees":round(error,4)})
        combined=base.copy()
        turned=inner.rotate(6*offset,resample=Image.Resampling.BICUBIC)
        combined.alpha_composite(turned,((base.width-turned.width)//2,(base.height-turned.height)//2))
        canvas.paste(combined,(10+i*(base.width+16),10),combined)
    canvas.thumbnail((940,520))
    canvas.save(output)
    return dict(measures, ticks_per_ring=[len(a) for a in angles],alignments=checks)


if __name__=="__main__":
    import json
    print(json.dumps(make_montage(ROOT/"demo/workbook.pdf",ROOT/"evidence/v3/assembled.png"),indent=2))
