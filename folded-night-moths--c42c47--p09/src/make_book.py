"""Make logical A5 pages and their two-sheet A4 saddle-stitch imposition."""
import argparse, io,json
from pathlib import Path
import fitz
from PIL import Image
from fontTools import subset
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
ROOT=Path(__file__).resolve().parents[1]
plates=json.loads((ROOT/'src/plates.json').read_text())
parser=argparse.ArgumentParser()
parser.add_argument('out',type=Path);parser.add_argument('--assets',type=Path,default=ROOT/'assets');args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
if any((args.out/f).exists() for f in ['reader-a5.pdf','booklet-a4.pdf']):parser.error('choose an empty output directory')
extra='对折以后，夜蛾醒了图版集一本虚构的夜行观察手记见闻卡请在左半页落三滴湿墨。沿中线对折，轻轻一按，从纸角慢慢揭开。写下此刻听见的声音。地点时刻纸纹墨色受印六幅夜蛾由一夜的六次停留组成'
chars=extra+str(plates)+''.join(chr(i) for i in range(32,128))
def font(path):
    f=TTFont('/usr/share/fonts/opentype/noto/'+path,fontNumber=2)
    sub=subset.Subsetter();sub.populate(text=chars);sub.subset(f)
    # Convert the subset's CFF CID outlines to indexed TrueType glyphs for PDF readers.
    order=f.getGlyphOrder();source=f.getGlyphSet();glyf=newTable('glyf');glyf.glyphs={}
    for name in order:
        pen=TTGlyphPen(None);source[name].draw(Cu2QuPen(pen,1,reverse_direction=True));glyf.glyphs[name]=pen.glyph()
    del f['CFF '];f['glyf']=glyf;f['loca']=newTable('loca');f.sfntVersion='\x00\x01\x00\x00'
    maxp=newTable('maxp');maxp.tableVersion=0x10000;maxp.numGlyphs=len(order);maxp.maxZones=1
    for attr in ['maxTwilightPoints','maxStorage','maxFunctionDefs','maxInstructionDefs','maxStackElements','maxSizeOfInstructions','maxComponentElements','maxComponentDepth']:setattr(maxp,attr,0)
    f['maxp']=maxp;f['post'].formatType=3.0;out=io.BytesIO();f.save(out);return out.getvalue()
serif=font('NotoSerifCJK-Regular.ttc'); sans=font('NotoSansCJK-Regular.ttc')
mm=72/25.4;w,h=148*mm,210*mm
ink=(.14,.15,.13);rust=(.58,.22,.12);gray=(.31,.32,.30)
doc=fitz.open()
def page():
    p=doc.new_page(width=w,height=h);p.insert_font(fontname='song',fontbuffer=serif);p.insert_font(fontname='goth',fontbuffer=sans);return p
def label(p,x,y,s,size=10,f='goth',c=ink):p.insert_text((x,y),s,fontsize=size,fontname=f,color=c)
def rule(p,x,y,xx,yy,col=gray):p.draw_line((x,y),(xx,yy),color=col,width=.42)
def img(p,n,rect):
    im=Image.open(args.assets/f'{n+1}-print.webp').convert('RGBA');bg=Image.new('RGB',im.size,'white');bg.paste(im,mask=im.getchannel('A'));out=io.BytesIO();bg.save(out,'JPEG',quality=93);p.insert_image(rect,stream=out.getvalue())
p=page()
label(p,28,40,'FOLD   /   FIELD NOTES',9,'cour');label(p,w-86,40,'19:12-04:51',8,'cour')
rule(p,28,55,w-28,55)
label(p,27,133,'对折以后，',37,'song');label(p,27,183,'夜蛾醒了',47,'song')
img(p,0,fitz.Rect(4,191,w-4,450))
label(p,28,487,'一本虚构的夜行观察手记',14,'song');label(p,28,512,'SIX IMPRESSIONS OF THE NIGHT',10,'cour',rust)
rule(p,28,h-43,w-28,h-43);label(p,28,h-25,'NOCTURNAL IMPRESSIONS    /    VOL. 01',8,'cour')
for n,s in enumerate(plates):
    p=page();label(p,23,37,'FIELD PLATE  /  %02d'%(n+1),10,'cour',rust);label(p,w-81,37,s['time'],11,'cour');rule(p,23,48,w-23,48)
    img(p,n,fitz.Rect(11,78,w-11,333))
    label(p,28,373,s['name'],31,'song');label(p,30,394,s['sub'].upper(),10,'cour',rust)
    chunks=[s['note'][i:i+23] for i in range(0,len(s['note']),23)]
    for j,c in enumerate(chunks): label(p,30,438+j*20,c,13,'song')
    label(p,30,518,s['site'],10,'goth',gray);rule(p,28,h-44,w-28,h-44);label(p,28,h-25,s['ink'],8,'goth',gray);label(p,w-55,h-25,'0%d / 06'%(n+1),7,'cour')
p=page();label(p,28,40,'FIELD CARD  /  07',10,'cour',rust);rule(p,28,51,w-28,51);label(p,28,98,'见闻卡',33,'song')
label(p,28,131,'请在左半页落三滴湿墨。',13,'song');label(p,28,153,'沿中线对折，轻轻一按，从纸角慢慢揭开。',13,'song')
p.draw_rect(fitz.Rect(28,185,w-28,417),color=gray,width=.45)
for yy in range(189,414,7):rule(p,w/2,yy,w/2,yy+2,(.6,.6,.55))
label(p,28,450,'地点',10);rule(p,57,452,190,452);label(p,212,450,'时刻',10);rule(p,242,452,w-28,452);label(p,28,489,'写下此刻听见的声音。',11,'song');rule(p,28,522,w-28,522)
doc.subset_fonts();doc.save(args.out/'reader-a5.pdf',deflate=True,garbage=4)
imposed=fitz.open()
for pair in [(7,0),(1,6),(5,2),(3,4)]:
    pg=imposed.new_page(width=297*mm,height=h)
    for side,index in enumerate(pair):
        offset=(side*148.5+.25)*mm
        pg.show_pdf_page(fitz.Rect(offset,0,offset+w,h),doc,index)
imposed.save(args.out/'booklet-a4.pdf',deflate=True,garbage=4)
