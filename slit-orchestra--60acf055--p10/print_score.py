"""Typeset the released plates with measured, rotated crops and full-act envelopes."""
import argparse
import io
from pathlib import Path
import numpy as np
from PIL import Image
from reportlab.lib.pagesizes import A3, landscape
from reportlab import __file__ as reportlab_path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from src.reader import read_plate, exposure
from src.score import NAMES,TITLES

W,H=landscape(A3)
BLACK='#171914'
PAPER='#F4F0E5'
RED='#A5301F'
ACTS=[
    ('I','A wheel catches. Three teeth ring against the shutter.',
     [(0,'First ticket'),(4,'Double punch'),(8,'The wheel returns')],
     [(0.120,'First bite'),(4.355,'Counter tooth'),(10.665,'Latch')]),
    ('II','The call crosses an empty hall. Each reflection arrives alone.',
     [(0,'Enter the hall'),(4,'Reflected call'),(8,'Into shadow')],
     [(1.255,'Parallel lights'),(4.695,'Glass echo'),(9.975,'Far threshold')]),
    ('III','The axle slows. One last note outlives the last footstep.',
     [(0,'Doors closing'),(4,'Coast'),(8,'Afterimage')],
     [(0.495,'Platform'),(4.535,'Sliding rail'),(10.380,'Departure')])
]
def sheet(release,output):
    # ReportLab ships Bitstream Vera and permits embedding it. Real advance
    # widths avoid mismatches between substitute PDF base fonts and viewers.
    font_dir = Path(reportlab_path).resolve().parent / 'fonts'
    for name, filename in [('Vera','Vera.ttf'), ('VeraBold','VeraBd.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(font_dir / filename)))
    c=Canvas(str(output),pagesize=(W,H),invariant=1)
    c.setTitle('Slit Orchestra — optical score in three movements')
    def color(v): c.setFillColor(HexColor(v))
    def rect(x,top,w,h,v):
        color(v);c.rect(x,H-top-h,w,h,fill=1,stroke=0)
    def tx(x,top,s,face='Vera',size=13,ink=BLACK):
        color(ink);c.setFont(face,size);c.drawString(x,H-top,s)
    def line(x1,y1,x2,y2,ink=BLACK,thick=.7):
        c.setStrokeColor(HexColor(ink));c.setLineWidth(thick);c.line(x1,H-y1,x2,H-y2)
    for i,(roman,narrative,cues,windows) in enumerate(ACTS):
        plate=read_plate(release/'plates'/(NAMES[i]+'.png'))
        raw=exposure(plate)
        rect(0,0,W,H,PAPER)
        tx(52,47,'SLIT ORCHESTRA', 'VeraBold',16)
        tx(225,47,'/   OPTICAL SCORE', 'Courier',13)
        tx(W-258,47,'FIELD SHEET     %02d / 03'%(i+1),'Courier',13)
        line(52,64,W-52,64)
        tx(50,115,'MOVEMENT '+roman,'Courier-Bold',15,RED)
        tx(48,204,TITLES[i],'Times-BoldItalic',86)
        tx(53,241,narrative,'Vera',20)
        tx(W-222,163,'%02d—%02d'%(i*12,i*12+12),'Times-Italic',43)
        tx(W-220,190,'REEL SECONDS','Courier',13)
        # 32 ms of actual film, transposed so time runs to the right.
        gap=11; sw=(W-104-2*gap)/3
        for k,(when,caption) in enumerate(windows):
            x=52+k*(sw+gap)
            tx(x,295,caption,'VeraBold',17)
            tx(x,318,f'{i*12+when:06.3f} s   /   256 rows','Courier',12)
            sec=int(when); y=round((when-sec)*8000)
            crop=plate[y:y+256,sec*96:(sec+1)*96].T
            # nearest-neighbor enlargement preserves hard paper/ink boundaries.
            img=Image.fromarray(crop).resize((1024,384),Image.Resampling.NEAREST)
            c.drawImage(ImageReader(img),x,H-477,sw,142)
            line(x,487,x+sw,487)
            for j in range(5):
                xx=x+sw*j/4
                line(xx,487,xx,494)
            tx(x,513,'0','Courier',12)
            tx(x+sw-40,513,'32 ms','Courier',12)
        tx(52,570,'DYNAMICS','Courier-Bold',13,RED)
        tx(168,570,'Peak deviation from 50% exposure per 10 ms','Vera',16)
        x0=52;x1=W-52;cy=629
        amp=np.max(np.abs(raw.reshape(1200,80)-.5),axis=1)
        path=c.beginPath();path.moveTo(x0,H-cy)
        for j,a in enumerate(amp):path.lineTo(x0+(x1-x0)*j/1199,H-cy+a*87)
        for j in range(1199,-1,-1):path.lineTo(x0+(x1-x0)*j/1199,H-cy-amp[j]*87)
        path.close();color(BLACK);c.drawPath(path,fill=1,stroke=0)
        line(x0,662,x1,662)
        for j in range(13):
            xx=x0+(x1-x0)*j/12;line(xx,662,xx,671)
            tx(xx-(9 if j==12 else 0),686,str(i*12+j),'Courier',11)
        for pos,word in cues:tx(x0+(x1-x0)*pos/12,722,word,'Times-Italic',21)
        line(52,755,W-52,755)
        tx(52,782,'READING THE PLATE','Courier-Bold',12,RED)
        tx(52,802,'White transmits. Time runs right in the enlargements.','Vera',13)
        tx(W/2,782,'SOURCE  /  '+NAMES[i]+'.png','Courier',12)
        tx(W/2,802,'12 lanes, 1 s each. Scan down, then move right. Aperture 3 rows.','Vera',13)
        c.showPage()
    c.save()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();sheet(a.release,a.output)
