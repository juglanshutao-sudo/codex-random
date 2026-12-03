"""Print portfolio and registration patterns, geometry shared with the dye engine."""
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from textile import BOARDS,RGB,LEVELS,layer,field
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


def folio(path,cfg,images,doses,case):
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
    r,c=cfg.rows//2,cfg.cols//2
    for j,key in enumerate(('drift','sill','open')):
        baseline=313-112*j
        txt(p,30,baseline+38,key.upper(),10,'Courier-Bold',verm)
        for k,d in enumerate(doses):
            xx=123+192*k
            if j==0:txt(p,xx,416,f'DOSE  {d:g}',10,'Courier')
            # Center a common folded-panel footprint for side-by-side comparison.
            im=images[key][k]
            u=cfg.px*c
            v=cfg.px*r
            crop=im.crop((u,v,u+cfg.px,v+cfg.px))
            picture(p,crop,xx,baseline,92,92)
    rule(p,30,65,690,65)
    txt(p,30,44,f'Row {r+1} / Column {c+1} / Layer {layer(cfg,r,c)+1}     Each window samples this panel of the opened cloth.',13,'Times-Roman')
    txt(p,30,25,'DRIFT = bias board. SILL = rectangular board. OPEN = unclamped packet. Relative dose.',9,'Courier',muted)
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
    p.showPage()
    trace_plate(p,cfg,images,case)
    p.showPage();p.save()


def board_pdf(path,cfg):
    p=Canvas(str(path),pagesize=A4,invariant=1,pageCompression=1)
    W,H=A4
    p.setTitle('Snow between boards | Full-scale registration patterns')
    for i,key in enumerate(('drift','sill')):
        txt(p,37,H-40,'CLAMP / INDIGO',11,'Helvetica-Bold')
        txt(p,414,H-40,'PATTERN   /   0'+str(i+1),10,'Courier',muted)
        rule(p,37,H-50,W-37,H-50)
        txt(p,37,H-105,'DRIFT / Bias board' if key=='drift' else 'SILL / Rectangular board',36,'Times-Italic')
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


def trace_plate(p,cfg,images,case):
    """Two views of the same panel, with probes pinned to physical sample centres."""
    p.setFillColor(HexColor(paper))
    p.rect(0,0,720,530,fill=1,stroke=0)
    txt(p,30,499,'CLAMP / INDIGO',10,'Helvetica-Bold')
    txt(p,531,499,'DYE TRACE   /     05',10,'Courier',muted)
    rule(p,30,490,690,490)
    txt(p,30,444,'Two points across a fold',38,'Times-Italic')
    r,c=case['panel_row_col']
    dose_label=' / '.join(f'{v:g}' for v in case['doses'])
    txt(p,30,417,f'DRIFT  /  Row {r} / Column {c} / Layer {case["layer"]}    Doses {dose_label}',11,'Courier')
    n=cfg.px
    side=180
    top=371
    left,right=76,435
    origin=[(c-1)*n,(r-1)*n]
    crop=images['drift'][-1].crop((*origin,origin[0]+n,origin[1]+n))
    picture(p,crop,left,top-side,side,side)
    txt(p,left,384,'OPENED PANEL',10,'Courier-Bold')
    txt(p,right,384,'BOARD REGISTRATION',10,'Courier-Bold')
    p.setFillColor(HexColor('#ebe6d4'))
    p.setStrokeColor(HexColor(muted))
    p.rect(right,top-side,side,side,fill=1)
    path=p.beginPath()
    for i,(u,v) in enumerate(BOARDS['drift']):
        (path.moveTo if i==0 else path.lineTo)(right+u*side,top-v*side)
    path.close()
    p.setFillColor(HexColor('#a8bcb6'))
    p.setStrokeColor(HexColor(ink))
    p.drawPath(path,fill=1,stroke=1)
    for point in case['points']:
        local=[a-b for a,b in zip(point['pixel'],origin)]
        cloth_uv=[(v+0.5)/n for v in local]
        board_uv=[v/(n-1) for v in point['folded_px']]
        for xx,uv in [(left,cloth_uv),(right,board_uv)]:
            x=xx+uv[0]*side
            y=top-uv[1]*side
            p.setStrokeColor(HexColor('#fffcee'))
            p.setFillColor(HexColor(verm))
            p.circle(x,y,4,fill=1)
            p.circle(x+11,y+11,7,fill=1)
            txt(p,x+8.4,y+8.3,point['mark'],8,'Helvetica-Bold','#fffcee')
    rule(p,285,278,406,278)
    rule(p,406,278,401,282)
    rule(p,406,278,401,274)
    flips=[name for name,k in [('X','mirror_x'),('Y','mirror_y')] if case[k]]
    txt(p,286,289,('MIRROR '+' + '.join(flips)) if flips else 'SAME ORIENTATION',9,'Courier',muted)
    txt(p,left,168,f'Origin in full cloth ({origin[0]}, {origin[1]}) px',9,'Courier')
    txt(p,right,168,'Shaded area = nominal board cover',9,'Courier')
    rule(p,30,150,690,150)
    for x,title in [(30,'MARK'),(80,'CLOTH PIXEL'),(210,'FOLDED PIXEL'),(345,'UPTAKE, THREE DOSES'),(572,'OPEN / LAST')]:
        txt(p,x,132,title,9,'Courier-Bold',muted)
    for i,point in enumerate(case['points']):
        y=107-24*i
        txt(p,30,y,point['mark'],12,'Helvetica-Bold',verm)
        for x,k in [(80,'pixel'),(210,'folded_px')]:
            txt(p,x,y,str(tuple(point[k])),11,'Courier')
        txt(p,345,y,'  '.join(f'{v:.3f}' for v in point['uptake']),11,'Courier')
        txt(p,572,y,f'{point["open_last"]:.3f}',11,'Courier')
    rule(p,30,63,690,63)
    txt(p,30,42,'Compare each mark with the same pixel in the unclamped packet at the final immersion.',12,'Times-Roman')
    txt(p,30,23,'Coordinates start at the upper left. Uptake ranges from 0 (undyed) to 1 (saturated).',9,'Courier',muted)
