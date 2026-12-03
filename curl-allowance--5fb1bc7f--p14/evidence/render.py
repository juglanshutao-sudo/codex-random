"""Regenerate visual audit images from the actual PDF and compare print directions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import fitz
from PIL import Image, ImageOps, ImageDraw
from curl import read_score
from model import compile_score
from printkit import Sheet, art, draw_piece, TINT, INK, GREEN, MUTED, PAPER

def img(page,width):
    p=page.get_pixmap(matrix=fitz.Matrix(width/page.rect.width,width/page.rect.width),alpha=False)
    return Image.frombytes('RGB',(p.width,p.height),p.samples)

def contact(ims,cols,width,pad=12):
    thumbs=[]
    for im in ims:
        im=im.copy();im.thumbnail((width,round(width*1.5)))
        thumbs.append(ImageOps.expand(im,border=1,fill='#ADB6AA'))
    h=max(im.height for im in thumbs);w=width+2
    result=Image.new('RGB',(cols*(w+pad)+pad,((len(ims)+cols-1)//cols)*(h+pad)+pad),'#DDE4D5')
    for i,im in enumerate(thumbs):result.paste(im,(pad+(i%cols)*(w+pad),pad+(i//cols)*(h+pad)))
    return result

def main():
    root=Path(__file__).resolve().parents[1];d=root/'evidence'
    s=read_score(root/'demo/score.json');p=compile_score(s)
    with fitz.open(root/'demo/kit.pdf') as doc:
        ims=[img(page,850) for page in doc]
        ims[0].save(d/'placement.png')
        ims[3].save(d/'cut-map.png')
        contact(ims,3,350).save(d/'all-pages.png')
    # Produce four actual layouts for the same work: field specimen, stock-first,
    # family atlas and horizontal classroom sequence.
    doc=fitz.open()
    plate=Sheet(doc); plate.header('A','Specimen sheet','标本定位','一件作品占据主画框，操作说明在尺标旁。')
    plate.rect(16,55,178,162,TINT);art(plate,s,17,56)
    plate.text(16,235,'实际大小  /  50 mm',12,GREEN);plate.line(16,244,66,244,GREEN,.5)
    sh=Sheet(doc);sh.header('B','Cutting bench','裁条工作台','上界排料占首屏，下方附装配缩略图。')
    for j,(sid,g) in enumerate(p['groups'].items()):
        b=s['batches'][j];y=61+j*31
        sh.text(16,y,b['name'],11);sh.line(16,y+8,190,y+8,MUTED,.5)
        x=16
        for cut in g['stocks'][0]['cuts']:
            w=(cut['end_mm']-cut['start_mm'])/g['stocks'][0]['length_mm']*174
            sh.rect(x,y+5,w,7,b['color'],PAPER);x+=w
    sh.rect(16,160,178,90,TINT);art(sh,s,55,163,.54,False)
    sh=Sheet(doc);sh.header('C','Shape catalogue','卷形图鉴','先识别捏形类型，再回到对应件号。')
    for j,shape in enumerate(['round','marquise','teardrop','scroll']):
        part=next(i.copy() for i in s['parts'] if i['shape']==shape)
        x=16+(j%2)*91;y=58+(j//2)*87
        sh.rect(x,y,86,80,TINT)
        part.update(x=0,y=0,angle=-25)
        color=next(b['color'] for b in s['batches'] if b['id']==part['batch'])
        draw_piece(sh,part,color,x+43,y+37,2.4,False);sh.text(x+6,y+70,part['id']+' / '+shape,12)
    sh=Sheet(doc);sh.header('D','Workshop sequence','三段课程卡','分栏展示测量、裁条与定位。')
    for j,(title,sub) in enumerate([('标定','测同批样卷'),('裁条','依上界预留'),('贴合','按编号放置')]):
        x=16+60*j;sh.rect(x,56,55,160,TINT);sh.text(x+4,71,title,18);sh.text(x+4,82,sub,10)
        if j==0:
            for a in range(3):
                part=s['parts'][11].copy();part.update(x=0,y=0)
                draw_piece(sh,part,GREEN,x+27,110+a*28,.7+.35*a,False)
        elif j==1:
            for a in range(8): sh.rect(x+6,108+8*a,40-a*2,3,s['batches'][a%3]['color'])
        else: art(sh,s,x+2,116,.29,False)
    catalog=[img(page,530) for page in doc];contact(catalog,4,285).save(d/'four-directions.png');doc.close()
if __name__=='__main__':main()
