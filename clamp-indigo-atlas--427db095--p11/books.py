"""Print portfolio and registration patterns, geometry shared with the dye engine."""
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from textile import BOARDS,RGB,LEVELS,layer,field,textile
import numpy as np
from PIL import Image

ink='#192d41'
muted='#55676b'
paper='#f3efdf'
verm='#a74432'


def txt(p,x,y,s,size=10,font='Helvetica',color=ink):
    p.setFillColor(HexColor(color))
    p.setFont(font,size)
    p.drawString(x,y,s)


def rule(p,x,y,X,Y,color=muted,weight=.5):
    p.setStrokeColor(HexColor(color))
    p.setLineWidth(weight)
    p.line(x,y,X,Y)


def picture(p,img,x,y,w,h):
    p.drawImage(ImageReader(img),x,y,w,h)


def folio(path,cfg,images,doses):
    W,H=720,530
    p=Canvas(str(path),pagesize=(W,H),invariant=1,pageCompression=1)
    p.setTitle('Snow between boards | Indigo study')
    for i,(key,title,caption) in enumerate([
            ('drift','Snow on the bias','A cut on the diagonal opens into a chain of frost.'),
            ('sill','Light at the sill','A square of winter light survives each fold.')]):
        p.setFillColor(HexColor(paper));p.rect(0,0,W,H,fill=1,stroke=0)
        txt(p,30,499,'CLAMP / INDIGO',10,'Helvetica-Bold')
        txt(p,509,499,'FIELD EDITION     /     PLATE 0'+str(i+1),9,'Courier',muted)
        rule(p,30,490,690,490)
        txt(p,29,444,title,41,'Times-Italic')
        txt(p,32,418,caption,12,'Times-Roman',muted)
        # Show complete cloth, preserving its true aspect.
        w,h=660,335
        scale=min(w/(cfg.cols*cfg.px),h/(cfg.rows*cfg.px))
        a,b=cfg.cols*cfg.px*scale,cfg.rows*cfg.px*scale
        picture(p,images[key][-1],30+(w-a)/2,65+(h-b)/2,a,b)
        rule(p,30,49,690,49)
        txt(p,30,29,f'{key.upper()}  /  IMMERSION {doses[-1]:g}',10,'Courier')
        txt(p,415,29,f'{cfg.cols} x {cfg.rows} PANELS     {cfg.cols*cfg.pitch:g} x {cfg.rows*cfg.pitch:g} mm',10,'Courier',muted)
        p.showPage()
    p.setFillColor(HexColor(paper));p.rect(0,0,W,H,fill=1,stroke=0)
    txt(p,30,499,'CLAMP / INDIGO',10,'Helvetica-Bold');txt(p,545,499,'PROCESS     /     03',10,'Courier',muted)
    rule(p,30,490,690,490)
    txt(p,30,449,'The immersion register',37,'Times-Italic')
    for j,(key,name) in enumerate([('drift','BIAS'),('sill','SILL'),('open','EXPOSED')]):
        baseline=313-112*j
        txt(p,30,baseline+38,name,10,'Courier-Bold',verm)
        for k,d in enumerate(doses):
            xx=123+192*k
            if j==0:txt(p,xx,416,f'DOSE  {d:g}',10,'Courier')
            # Center a common folded-panel footprint for side-by-side comparison.
            im=images[key][k]
            u=cfg.px*(cfg.cols//2)
            v=cfg.px*(cfg.rows//2)
            crop=im.crop((u,v,u+cfg.px,v+cfg.px))
            picture(p,crop,xx,baseline,92,92)
    rule(p,30,65,690,65)
    txt(p,30,44,'The same central panel in all nine windows. Exposure increases from left to right.',13,'Times-Roman')
    txt(p,30,25,'EXPOSED  /  packet without either board. Relative immersion units. Simulated cotton.',9,'Courier',muted)
    p.showPage()
    p.setFillColor(HexColor(paper));p.rect(0,0,W,H,fill=1,stroke=0)
    txt(p,30,499,'CLAMP / INDIGO',10,'Helvetica-Bold')
    txt(p,531,499,'SECTION     /     04',10,'Courier',muted)
    rule(p,30,490,690,490)
    txt(p,30,444,'Inside the packet',39,'Times-Italic')
    txt(p,30,418,'Unfolded traces sampled halfway down each board, from top face to bottom face.',12,'Times-Roman')
    for j,key in enumerate(('drift','sill')):
        x=30+340*j
        txt(p,x,375,key.upper()+'   /   HALF-PITCH SECTION',10,'Courier-Bold',verm)
        n=cfg.px
        yy=n//2
        section=np.stack([field(cfg,key,doses[-1],z)[yy] for z in range(cfg.cols*cfg.rows)])
        rgb=np.stack([np.interp(section,LEVELS,[v[k] for v in RGB]) for k in range(3)],axis=2)
        img=Image.fromarray(rgb.astype('uint8')).resize((n,12*len(section)),Image.Resampling.NEAREST)
        picture(p,img,x,149,315,193)
        for z in range(1,len(section)):
            rule(p,x,342-z*193/len(section),x+315,342-z*193/len(section),paper,0.4)
        a,b=0,1
        cross=[]
        poly=BOARDS[key]
        for (aa,bb),(cc,dd) in zip(poly,poly[1:]+poly[:1]):
            if min(bb,dd)<=yy/(n-1)<max(bb,dd):
                cross.append(aa+(cc-aa)*(yy/(n-1)-bb)/(dd-bb))
        a,b=sorted(cross)
        rule(p,x+315*a,350,x+315*b,350,ink,5)
        txt(p,x,123,f'{cfg.cols*cfg.rows} LAYERS / DOSE {doses[-1]:g}',10,'Courier')
    rule(p,30,92,690,92)
    txt(p,30,65,'The solid bars locate the boards. Pale columns are the regions they protect.',13,'Times-Roman')
    txt(p,30,42,'One horizontal band per layer. Physical thickness exaggerated.',10,'Courier',muted)
    p.showPage();p.save()


def board_pdf(path,cfg):
    p=Canvas(str(path),pagesize=A4,invariant=1,pageCompression=1)
    W,H=A4
    p.setTitle('Snow between boards | Full-scale registration patterns')
    for i,key in enumerate(('drift','sill')):
        txt(p,37,H-40,'CLAMP / INDIGO',11,'Helvetica-Bold')
        txt(p,414,H-40,'PATTERN   /   0'+str(i+1),10,'Courier',muted)
        rule(p,37,H-50,W-37,H-50)
        txt(p,37,H-105,'Bias board' if key=='drift' else 'Sill board',36,'Times-Italic')
        txt(p,37,H-131,'Cut both solid contours. Dashed squares register the folded packet.',12,'Times-Roman')
        pitch=cfg.pitch*mm
        for k,center in enumerate((W*0.27,W*0.73)):
            x=center-pitch/2; top=H-180
            txt(p,x,top+12,['FACE A','FACE B'][k],9,'Courier')
            p.saveState();p.setDash([3,3]);p.setStrokeColor(HexColor(muted))
            p.rect(x,top-pitch,pitch,pitch);p.restoreState()
            path1=p.beginPath()
            for n,(u,v) in enumerate(BOARDS[key]):
                (path1.moveTo if n==0 else path1.lineTo)(x+u*pitch,top-v*pitch)
            path1.close();p.setStrokeColor(HexColor(ink));p.setLineWidth(1.3);p.drawPath(path1)
            # Registration arrow stays inside each board, aligned with page north.
            ax=x+(0.11 if key=='drift' else 0.50)*pitch; ay=top-0.43*pitch
            rule(p,ax,ay,ax,ay+0.13*pitch,verm,1)
            rule(p,ax,ay+0.13*pitch,ax-2,ay+0.13*pitch-3,verm,.8)
            rule(p,ax,ay+0.13*pitch,ax+2,ay+0.13*pitch-3,verm,.8)
        base=H-405
        rule(p,37,base,W-37,base)
        txt(p,37,base-28,'Registration',20,'Times-Italic')
        for j,s in enumerate([
            f'01   Start with {cfg.cols*cfg.pitch:g} x {cfg.rows*cfg.pitch:g} mm cloth. Mark a {cfg.pitch:g} mm square grid.',
            f'02   Accordion the {cfg.cols} columns left to right. Fold the resulting strip',
            f'     into {cfg.rows} rows, top to bottom. Keep the first panel as the origin.',
            '03   Stack the cut boards parallel, both arrows pointing to the original top.',
            '     Slip the folded cloth between them, aligned to the dashed square.',
            '04   Clamp across the common area. The exposed edges take dye first.']):
            txt(p,37,base-55-15*j,s,10,'Courier')
        txt(p,37,base-166,'Layer order in the opened cloth',15,'Times-Italic')
        cell=min(18,91/cfg.rows,150/cfg.cols)
        for r in range(cfg.rows):
            for c in range(cfg.cols):
                x=37+c*cell;y=base-180-(r+1)*cell
                p.setLineWidth(.4);p.setStrokeColor(HexColor(muted));p.rect(x,y,cell,cell)
                txt(p,x+2,y+cell*.25,str(layer(cfg,r,c)+1),min(9,cell*.6),'Courier')
        txt(p,218,base-200,'1 = first outer layer',10,'Courier')
        txt(p,218,base-218,'Top is the upper edge on this page.',10,'Courier')
        yy=73
        rule(p,37,yy,37+50*mm,yy,ink,1)
        for k in range(6):rule(p,37+10*mm*k,yy-4,37+10*mm*k,yy+4,ink,.8)
        txt(p,37,52,'50 mm check bar',10,'Courier')
        txt(p,240,52,'A4   /   PRINT AT 100%   /   ACTUAL SIZE',10,'Courier')
        p.showPage()
    p.save()
