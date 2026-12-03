"""Two true-size landscape print pages, with drawings expressed in millimetres."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from PIL import Image
import numpy as np
import reportlab
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Ship the font subsets in each PDF so printer fallback cannot change the glyph widths.
_font_dir=Path(reportlab.__file__).parent/'fonts'
for _name,_file in [('Vera','Vera.ttf'),('VeraBold','VeraBd.ttf')]:
    pdfmetrics.registerFont(TTFont(_name,str(_font_dir/_file)))
from optics import edges

PAPERS={'A4':(297,210),'Letter':(279.4,215.9)}
INK='#203b3c'
ACCENT='#a24c33'
GRAY='#506665'

class Page:
    def __init__(self,path,paper):
        self.w,self.h=PAPERS[paper]
        self.c=Canvas(str(path),pagesize=(self.w*mm,self.h*mm),invariant=1,pageCompression=1)
        self.c.setTitle('Two Station Fold | print and assembly')
    def text(self,x,y,s,size=9,font='Helvetica',color=INK):
        self.c.setFillColor(color);self.c.setFont('VeraBold' if 'Bold' in font else 'Vera',size)
        self.c.drawString(x*mm,(self.h-y)*mm,s)
    def line(self,x,y,xx,yy,color=GRAY,width=.25,dash=None):
        self.c.setStrokeColor(color);self.c.setLineWidth(width*mm)
        self.c.setDash([d*mm for d in dash] if dash else [])
        self.c.line(x*mm,(self.h-y)*mm,xx*mm,(self.h-yy)*mm)
    def box(self,x,y,w,h):
        for a,b in zip([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],[(x+w,y),(x+w,y+h),(x,y+h),(x,y)]):
            self.line(*a,*b)
    def title(self,no,name,sub):
        self.text(13,13,'TWO STATION FOLD   /   PRINT WORKSHOP',9,'Helvetica-Bold',ACCENT)
        self.text(13,27,name,28,'Times-Bold')
        self.text(13,35,sub,9)
        self.text(self.w-30,13,no+' / 02',9,'Courier')
    def calibration(self):
        y=self.h-12
        self.line(13,y,63,y,INK,.35)
        for x in [13,63]:self.line(x,y-2,x,y+2,INK,.35)
        self.text(67,y+1,'50 mm   |   Print single-sided at 100% / Actual size.',8)
    def image(self,img,x,y,w,h):
        self.c.drawImage(ImageReader(Image.fromarray(img)),x*mm,(self.h-y-h)*mm,w*mm,h*mm)

def kit(path,cfg,strip,worst):
    p=Page(path,cfg['paper'])
    p.title('01','The folded print','Score each crease between its matching ticks before trimming the four corners.')
    w=cfg['faces']*cfg['face_mm'];h=cfg['height_mm']
    x=(p.w-w)/2;y=44+(126-h)/2
    p.image(strip,x,y,w,h)
    for i in range(1,cfg['faces']):
        xx=x+i*cfg['face_mm']
        label='M' if i%2 else 'V'
        color=ACCENT if i%2 else INK
        for top,bot in [(y-3,y),(y+h,y+h+3)]:p.line(xx,top,xx,bot,color,.2)
        p.text(xx-.8,y-4,label,6,'Helvetica-Bold',color)
    for dx,sx in [(0,-1),(w,1)]:
        for dy,sy in [(0,-1),(h,1)]:
            p.line(x+dx+sx*.6,y+dy,x+dx+sx*3.5,y+dy)
            p.line(x+dx,y+dy+sy*.6,x+dx,y+dy+sy*3.5)
    p.text(13,p.h-30,'M   Mountain: ridge toward you, printed side out.',9,'Helvetica-Bold',ACCENT)
    p.text(13,p.h-23,'V   Valley: crease away from you, printed sides face each other.',9)
    p.calibration();p.c.showPage()
    p.title('02','Mount & stations','Cut out the base and tabs. Back the base with card if needed. The solid zigzag locates the lower edge.')
    pts=edges(cfg);span=float(np.ptp(pts[:,0]));relief=float(np.ptp(pts[:,1]))
    bw,bh=span+18,relief+25; bx=(p.w-bw)/2;by=42
    p.box(bx,by,bw,bh)
    ox=p.w/2;oz=by+bh-7-relief
    p.text(bx+3,by+5,'BASE   /   BACK',7,'Helvetica-Bold')
    p.line(ox-1.6,oz,ox+1.6,oz,INK,.2)
    p.line(ox,oz-1.6,ox,oz+1.6,INK,.2)
    p.text(ox+2,oz-2,'0',6)
    for a,b in zip(pts,pts[1:]):p.line(ox+a[0],oz+a[1],ox+b[0],oz+b[1],ACCENT,.45)
    p.text(bx+2,by+bh-2,'L',7,'Helvetica-Bold')
    p.text(ox-9,by+bh-2,'FRONT',7,'Helvetica-Bold')
    p.text(bx+bw-4,by+bh-2,'R',7,'Helvetica-Bold')
    tab_y=by+bh+7;tw=min(10,cfg['face_mm']*.7);n=min(cfg['faces'],8)
    tab_start=13
    for i in range(n):
        tx=tab_start+i*(tw+2)
        p.box(tx,tab_y,tw,16);p.line(tx,tab_y+7,tx+tw,tab_y+7,ACCENT,.2,[1,1])
    p.text(tab_start,tab_y+21,'Cut tabs. Fold at the dashes.',8,'Helvetica-Bold')
    p.text(128,tab_y+5,'1. Stand the folded print on the zigzag, image facing FRONT.',9)
    p.text(128,tab_y+11,'2. Glue one tab leg to the base behind a face and one to its back.',9)
    p.text(128,tab_y+17,'3. Space tabs along the width, including the two end faces.',9)
    panel_y=tab_y+31
    p.text(13,panel_y,'Viewing positions',17,'Times-Bold')
    p.text(13,panel_y+8,'Top view. Measure from the midpoint of the BACK crease baseline.',9)
    p.text(13,panel_y+14,'Place your eye at half the sheet height and aim at the baseline midpoint.',9)
    for i,key in enumerate(('left','right')):
        sx,sz=cfg[key]; letter='L' if i==0 else 'R'
        p.text(13,panel_y+23+i*6,f'{letter}    {abs(sx):g} mm {key}   /   {sz:g} mm forward',10,'Courier')
    p.text(13,panel_y+39,f'Folded width {span:.1f} mm   /   relief {relief:.1f} mm   /   eye height {cfg["height_mm"]/2:g} mm',8)
    # Same scale on both axes, left/right symmetric drawing box is not assumed.
    allpts=np.vstack([pts,np.array([cfg['left'],cfg['right']])])
    low=allpts.min(axis=0);high=allpts.max(axis=0)
    scale=min(84/max(1,high[0]-low[0]),33/max(1,high[1]-low[1]))
    def loc(pt):return np.array([p.w-100,panel_y+2])+(pt-low)*scale
    origin=loc(np.array([0.,0.]))
    for key in ('left','right'):
        eye=loc(np.array(cfg[key]));p.line(*origin,*eye,GRAY,.23,[1,1])
        p.text(eye[0]-1.2,eye[1]+3,key[0].upper(),8,'Helvetica-Bold',ACCENT)
    for a,b in zip(pts,pts[1:]):p.line(*loc(a),*loc(b),INK,.5)
    p.text(13,p.h-33,'Eye placement sensitivity',10,'Helvetica-Bold')
    shifts=[]
    for key in ('left','right'):
        r=worst[key]
        shifts.append(f"{key[0].upper()}: dx {r['dx_mm']:+d} / dz {r['dz_mm']:+d} mm")
    p.text(13,p.h-27,'Largest sampled image error: '+'     '.join(shifts)+'.   See placement.pdf for the two maps.',8)
    p.calibration();p.c.showPage();p.c.save()
