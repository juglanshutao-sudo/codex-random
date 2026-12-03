"""Issue the two plates, independent papers, knife and mounting sheets."""
import csv, json,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
import fitz
from scene import *
from papers import material,S
OUT=Path('edition');OUT.mkdir(exist_ok=True)
TEAL='#204f55';INK='#283837';CLAY='#994f36';PAPER='#f6f0e4'
PXS=14
FONTS={'serif':'/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc','bold':'/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc','sans':'/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'}
def color(c,v):c.setFillColor(HexColor(v))
def line(c,ps,col,w=.14):
    c.setStrokeColor(HexColor(col));c.setLineWidth(w*mm)
    p=c.beginPath()
    for i,(x,y) in enumerate(ps):
        (p.lineTo if i else p.moveTo)(x*mm,(c.ht-y)*mm)
    c.drawPath(p)
def txt(c,x,y,st,sz,face='sans',col=INK):
    # Each glyph is embedded as an alpha mask, including all Chinese inscriptions.
    f=ImageFont.truetype(FONTS[face],round(sz*PXS),index=2)
    box=f.getbbox(st,anchor='ls',stroke_width=0)
    w=box[2]-box[0]+2;h=box[3]-box[1]+2
    im=Image.new('RGBA',(w,h));dd=ImageDraw.Draw(im)
    dd.text((1-box[0],1-box[1]),st,fill=col,font=f,anchor='ls')
    c.drawImage(ImageReader(im),(x+(box[0]-1)/PXS)*mm,(c.ht-y-(box[3]+1)/PXS)*mm,w/PXS*mm,h/PXS*mm,mask='auto')
def latin(c,x,y,st,sz=2.9,col=INK,font='Courier'):
    c.setFont(font,sz*mm);color(c,col);c.drawString(x*mm,(c.ht-y)*mm,st)
def page(c,w,h):
    c.setPageSize((w*mm,h*mm));c.ht=h
def img(c,x,y,im,w,h):
    c.drawImage(ImageReader(im),x*mm,(c.ht-y-h)*mm,w*mm,h*mm)
def bg(c,w,h,col):
    color(c,col);c.rect(0,0,w*mm,h*mm,fill=1,stroke=0)
def pdf(path,title):
    c=canvas.Canvas(str(path),pageCompression=1,invariant=1);c.setTitle(title);c.setAuthor('渡口两岸 / Ferry Counterpart');return c
def render(path,n,dpi,out):
    with fitz.open(path) as doc:
        pix=doc[n].get_pixmap(dpi=dpi,alpha=False);pix.save(out)
sheets={k:material(k) for k in 'AB'}
labelim=labels(S)
assign={i:p for i,cn,en,seed,p in PARTS}
morning=np.isin(labelim,[i for i in assign if assign[i]=='A'])
plates=[]
for rev in (False,True):
    art=Image.fromarray(np.where((morning^rev)[:,:,None],np.asarray(sheets['A']),np.asarray(sheets['B'])))
    plates.append(art)
# Independent finished edition and a separate fabrication kit.
dip=OUT/'diptych.pdf'; c=pdf(dip,'渡口两岸 · 晨潮 / 暮汐')
page(c,376,244);bg(c,376,244,PAPER)
latin(c,25,12,'FERRY / COUNTERPART',2.75,TEAL)
txt(c,25,28,'渡 口 两 岸',9.9,'serif')
txt(c,305,22,'双料镶嵌纸本',3.5,'serif',TEAL)
latin(c,305,28,'PAPER INTARSIA',2.45)
for x,t,small,art,idx in [(25,'晨潮','The morning crossing',plates[0],'I'),(199,'暮汐','The evening return',plates[1],'II')]:
    img(c,x,39,art,W,H)
    line(c,[(x,222),(x+W,222)],'#9f9b87',.16)
    txt(c,x,232,t,6.4,'serif');latin(c,x+20,231.5,small,4.2,INK,'Times-Italic')
    latin(c,x+141,231,idx,3.1,CLAY)
c.showPage();c.save()
with open(OUT/'allocation.csv','w',newline='') as f:
    wr=csv.writer(f);wr.writerow(['part','name','morning','evening','seed_x_mm','seed_y_mm'])
    for i,cn,en,(x,y),v in PARTS:wr.writerow([i,cn,v,'B' if v=='A' else 'A',x,y])
OX,OY=29,51
def toolpath(c,ox=OX,oy=OY,ink='#242424'):
    for ps in P.values():line(c,[(ox+x,oy+y) for x,y in ps],ink,.17)
    line(c,[(ox,oy),(ox+W,oy),(ox+W,oy+H),(ox,oy+H),(ox,oy)],ink,.17)
def marks(c):
    for x,y in [(OX-4,OY-4),(OX+W+4,OY-4),(OX-4,OY+H+4),(OX+W+4,OY+H+4)]:
        line(c,[(x-2,y),(x+2,y)],INK,.15);line(c,[(x,y-2),(x,y+2)],INK,.15)
def kithead(c,num,en,title,sub):
    page(c,210,297)
    latin(c,18,14,'FERRY / COUNTERPART     |     WORKSHOP EDITION',2.65,TEAL)
    latin(c,173,14,f'{num} / 06',2.65,TEAL);line(c,[(18,18),(192,18)],TEAL,.21)
    txt(c,18,32,title,7.2,'serif');latin(c,130,31,en,3,CLAY)
    txt(c,18,40,sub,3.1)
def kitfoot(c,lin1,lin2):
    txt(c,21,248,lin1,3.25);txt(c,21,256,lin2,3.25)
    line(c,[(21,278),(71,278)],INK,.25)
    for x in [21,31,41,51,61,71]:line(c,[(x,276),(x,279)],INK,.23)
    latin(c,21,285,'50 mm   |   ACTUAL SIZE',2.5)
    txt(c,145,281,'A4 · 原尺寸 100%',3.1)
kit=OUT/'print-kit.pdf';c=pdf(kit,'渡口两岸 · 六页等大制版工单')
for k,cn,n in [('A','赭金纹纸',1),('B','靛青纹纸',2)]:
    kithead(c,f'0{n}',f'STOCK {k}',cn,f'材料 {k}　图面朝上。保持原方向，用四角的十字对位。')
    img(c,OX,OY,sheets[k],W,H);marks(c)
    kitfoot(c,'图心 152 × 178 毫米。打印驱动选择「实际大小」，关闭适合页面。','先用直尺核对下方 50 毫米线段，再对齐两张纹纸。');c.showPage()
kithead(c,'03','SHARED KNIFE','共用刀路','母样在上，纹纸 A 居中，B 在下。三张朝向相同，对准十字后固定白边。')
marks(c);toolpath(c)
kitfoot(c,'内岛先切：日轮、篷窗、船体。随后切三条横贯边界，外框留到最后。','图心内的黑线每条只走一次。交叉定位标和比例尺留在废边。');c.showPage()
for rev in [False,True]:
    nm='暮汐' if rev else '晨潮'; num='05' if rev else '04'
    kithead(c,num,'MOUNT / '+('II' if rev else 'I'),nm+' · 装配底板','底板正面朝上，按片号和材料字母在轮廓内试拼，核对后粘贴。')
    toolpath(c,ink='#b4b1a8');marks(c)
    for i,cn,en,(x,y),v in PARTS:
        vv=('B' if v=='A' else 'A') if rev else v
        latin(c,OX+x-3.1,OY+y+.8,f'{i}{vv}',3.4,TEAL,'Helvetica-Bold')
    kitfoot(c,'圈内孔洞属于邻片；船体的篷窗与天空的日轮分别拿取、分别落位。','检查两幅同号件是否一张 A、一张 B。待胶干后可裁掉底板白边。');c.showPage()
kithead(c,'06','VERSO LABELS','背签与分片清点','沿淡灰框裁下对应背签，成品完成后贴于背面。')
for idx,rev in enumerate([False,True]):
    x=21;y=55+idx*95
    line(c,[(x,y),(189,y),(189,y+79),(x,y+79),(x,y)],'#b4b1a8',.2)
    latin(c,x+7,y+9,'FERRY / COUNTERPART     '+('II' if rev else 'I'),2.7,TEAL)
    txt(c,x+7,y+22,'渡口两岸 · '+('暮汐' if rev else '晨潮'),6,'serif')
    for j,(i,cn,en,_,v) in enumerate(PARTS):
        xx=x+7+39*(j%4);yy=y+41+12*(j//4)
        vv=('B' if v=='A' else 'A') if rev else v
        txt(c,xx,yy,f'{i:02d}  {cn}  {vv}',3.6)
    txt(c,x+7,y+69,'纸本镶嵌　152 × 178 mm　　　装配人 __________________',3.1)
kitfoot(c,'A 为赭金，B 为靛青。两张纸共取十四片，晨、暮各用七片。','背签是清点表；装配时以第 4、5 页正向底板定位。');c.showPage();c.save()
# Standalone vector knife, in the *same* 152 x 178 mm art coordinate frame.
def svgpath(ps):
    return 'M'+' L'.join('%.4f,%.4f'%(x,y) for x,y in ps)
svg='<svg xmlns="http://www.w3.org/2000/svg" width="152mm" height="178mm" viewBox="0 0 152 178"><g fill="none" stroke="black" stroke-width=".17">'
for key,ps in P.items():svg+=f'<path id="{key}" d="{svgpath(ps)}"/>'
svg+='<path id="trim" d="M0 0H152V178H0Z"/></g></svg>'
(OUT/'knife.svg').write_text(svg)
render(dip,0,105,'evidence/blind-diptych.png')
render(kit,2,84,'evidence/blind-knife.png')
render(kit,3,84,'evidence/blind-map.png')
# Proof the entire six-page sequence from PDF rasterization, including backs.
with fitz.open(kit) as doc:
    contact=Image.new('RGB',(936,884),'#eee9de')
    for i,p in enumerate(doc):
        pix=p.get_pixmap(matrix=fitz.Matrix(.5,.5))
        im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        contact.paste(im,(7+(i%3)*312,7+(i//3)*442))
    contact.save('evidence/kit-contact.png')
with Image.open('evidence/blind-diptych.png') as im:
    im.thumbnail((390,480),Image.Resampling.LANCZOS);im.save('evidence/blind-small.png')
