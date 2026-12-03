"""Verify links, printed cells, poems and folios in the actual reader copy."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import fitz
from PIL import Image

from routes import (GATES, LEAVES, MS, PAGE, QUESTIONS, ROOT, STAMPS, VOICES,
                    all_routes, entry, next_leaf, validate)

def compact(s):
    return ''.join(s.split())

def need_text(page, rect, value):
    actual=compact(page.get_textbox(fitz.Rect(*rect)))
    assert compact(value) in actual, (page.number+1, rect, value, actual)

def need_link(page, x, y, dest):
    links=[l['page']+1 for l in page.get_links() if fitz.Point(x,y) in l['from']]
    assert links == [dest], (page.number+1,x,y,dest,links)

def verify(reader, rows):
    assert len(reader)==24
    validate(rows)
    for i,p in enumerate(reader,1):
        need_text(p,(280,545,393,579),f'{i:02d} / 24')
        assert '\ufffd' not in p.get_text() and '\0' not in p.get_text()
        assert all(x['kind']==fitz.LINK_GOTO and 0<=x['page']<24 for x in p.get_links())
    # Test visible ink on the first 5 CJK characters of every individual poem
    # line. A valid ToUnicode map alone cannot detect an empty rendered CFF.
    for p in list(reader)[4:22]:
        for verse in range(4):
            baseline=247 + verse*31
            pm=p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),clip=fitz.Rect(30,baseline-13,102,baseline+2),colorspace=fitz.csGRAY)
            ink_pixels=sum(c<180 for c in pm.samples)
            assert ink_pixels>120, (p.number+1,verse+1,'empty glyphs',ink_pixels)
    for r in rows:
        obj,v=entry(r['question'],r['die'])
        x=(127,232,337)[QUESTIONS.index(r['question'])]
        y=221+45*(r['die']-1)
        need_text(reader[2],(x-46,y,x+46,y+42),f'{r["street"]} {r["gate"]:02d}')
        need_link(reader[2],x,y+20,4)
        x=(190,267,344)[v]; y=221+45*obj
        need_text(reader[3],(25,y,145,y+44),r['street'])
        need_text(reader[3],(x-35,y,x+35,y+43),f'{r["pages"][3]:02d}页')
        need_link(reader[3],x,y+20,r['pages'][3])
        first=reader[r['pages'][3]-1]
        need_text(first,(159,411,217,448),r['stamp'])
        need_link(first,175,427,23)
        x={1:100,2:200,0:300}[v]; y=222+45*obj
        need_text(reader[22],(x-2,y,x+74,y+42),r['stamp']+f'{r["pages"][5]:02d}')
        need_link(reader[22],x+15,y+19,r['pages'][5])
        second=reader[r['pages'][5]-1]
        need_text(second,(86,453,235,481),f'第 {r["third"]:02d} 页')
        need_link(second,125,469,r['third'])
        need_link(second,253,469,24)
        need_link(reader[r['third']-1],132,498,24)
        for n,voice in zip((r['pages'][3],r['pages'][5],r['third']),r['voices']):
            p=reader[n-1]
            need_text(p,(25,154,285,189),voice)
            for j,line in enumerate(MS['pieces'][obj][VOICES[LEAVES[n-5][1]]].splitlines()):
                need_text(p,(23,222+j*31,395,258+j*31),line)
    need_text(reader[23],(24,245,396,417),MS['closing'])
    # Exercise the exact misdelivery noted in the blind review using printed
    # cells / visual labels and their actual PDF destinations, not the route map.
    for row, labels in enumerate((('问号','点数'),('街名','门牌'),('物件','戳字'),('首封页','回信页'))):
        for x,label in zip((28,217),labels):
            y=385+row*43
            need_text(reader[1],(x-1,y-17,x+40,y+6),label)
            # 127pt wide, 25pt high, visibly blank before the pencil baseline.
            pm=reader[1].get_pixmap(clip=fitz.Rect(x+43,y-23,x+170,y+1),colorspace=fitz.csGRAY)
            assert min(pm.samples)>225, (label, 'writing space occupied')
    need_text(reader[2],(292,267,382,308),'裁衣埠 12')
    need_text(reader[3],(232,446,302,489),'07 页')
    need_text(reader[6],(158,412,217,447),'棉衣')
    need_text(reader[22],(197,447,275,489),'空格 07')
    need_link(reader[22],216,467,7)
    need_text(reader[6],(25,514,394,541),'若又回到首封')
    need_link(reader[6],190,527,23)
    need_text(reader[22],(24,493,398,541),'按 02 页存根翻回首封')
    need_link(reader[22],144,505,2)
    need_text(reader[22],(98,447,176,489),'棉衣 18')
    need_link(reader[22],113,467,18)
    need_link(reader[17],255,469,24)
    for bad in [('甲','0'),('丁','3'),('甲','7'),('乙','fish')]:
        run=subprocess.run([sys.executable,str(ROOT/'src/routes.py'),*bad],capture_output=True)
        assert run.returncode==2, (bad,run.returncode)
    return sum(len(page.get_links()) for page in reader)

def impose(reader,target):
    doc=fitz.open()
    w=297/25.4*72; h=210/25.4*72
    for i in range(6):
        for pair in ((24-2*i,1+2*i),(2+2*i,23-2*i)):
            p=doc.new_page(width=w,height=h)
            for j,num in enumerate(pair):
                box=fitz.Rect(j*w/2,0,(j+1)*w/2,h)
                p.show_pdf_page(box, reader, num-1)
    doc.set_metadata(dict(title='退信签书 · A4 骑马订拼版'))
    doc.save(target,garbage=4,deflate=True)
    doc.close()
    with fitz.open(target) as proof:
        assert len(proof)==12
        got=[]
        for p in proof:
            got.extend(int(i) for i in re.findall(r'(\d{2})\s*/\s*24',p.get_text()))
        assert got == [page for i in range(6) for page in (24-2*i,1+2*i,2+2*i,23-2*i)],got
        side=proof[1]
        # Side two is the 02/23 spread. Re-read both revised areas in print size.
        left=side.get_textbox(fitz.Rect(12,333,w/2-4,542))
        right=side.get_textbox(fitz.Rect(w/2+4,490,w-12,544))
        assert all(label in left for label in ('问号','点数','街名','门牌','物件','戳字','首封页','回信页'))
        assert '存根翻回首封' in compact(right)
        raster(side,1).save(ROOT/'evidence/plates/imposed-02-23.png',optimize=True)

def raster(pg,zoom=1):
    pm=pg.get_pixmap(matrix=fitz.Matrix(zoom,zoom),alpha=False)
    return Image.frombytes('RGB',(pm.width,pm.height),pm.samples)

def plates(reader,dest):
    dest.mkdir(parents=True,exist_ok=True)
    # A full-resolution triptych for a blind read and a printer's contact sheet.
    for name, pages, zoom, columns in [('reader-proof',[1,3,6],1.25,3),
                                      ('all-folios',range(1,25),.56,6)]:
        imgs=[raster(reader[p-1],zoom) for p in pages]
        w,h=imgs[0].size; gutter=12
        sheet=Image.new('RGB',(columns*(w+gutter)+gutter,((len(imgs)+columns-1)//columns)*(h+gutter)+gutter),'#c3c4b7')
        for i,im in enumerate(imgs): sheet.paste(im,(gutter+(i%columns)*(w+gutter),gutter+(i//columns)*(h+gutter)))
        sheet.save(dest/f'{name}.png',optimize=True)
    for p in (2,4,16,20,23,24):
        raster(reader[p-1],1.18).save(dest/f'folio-{p:02d}.png',optimize=True)

if __name__=='__main__':
    pp=argparse.ArgumentParser(description=__doc__)
    pp.add_argument('--pdf',type=Path,default=ROOT/'edition/postmark-lots.pdf')
    pp.add_argument('--artifacts',action='store_true',help='Regenerate the imposed edition, proof images and route table.')
    a=pp.parse_args()
    rows=all_routes()
    with fitz.open(a.pdf) as reader:
        count=verify(reader,rows)
        print(f'PASS: 24 printed folios; 18 street, gate and return lookups; 72 manuscript lines; {count} internal links; three-voice routes, exits and four erroneous inputs. Eight pencil areas; wrong 空格→07, recover 棉衣→18→24.')
        if a.artifacts:
            impose(reader,ROOT/'edition/postmark-lots-A4-booklet.pdf')
            plates(reader,ROOT/'evidence/plates')
            (ROOT/'evidence/routes.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
            print('PASS: 12 imposed sides, 6 A4 sheets, page permutation and first spread. Proofs and routes saved.')
