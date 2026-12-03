"""排印 A5 双面诗笺，同时排出可折叠背页的网页与朗读本。"""
import io
import json
import os
import textwrap
from pathlib import Path
from html import escape
from fontTools import subset
from fontTools.ttLib import TTFont
import fitz

ROOT = Path(__file__).resolve().parent
ED = ROOT / 'edition'
BOOK = '最后一筐床单'
ORDER = ('ABCD', 'BEDF', 'EGFH', 'GCHA')
POEMS = json.loads((ROOT / 'poems.json').read_text())
PAPER = (0.981, .969, .930)
INK = (.145, .164, .148)
RUST = (.548, .232, .158)
MUTED = (.292, .319, .281)
RULE = (.666, .654, .582)
W, H = (148 * 72 / 25.4, 210 * 72 / 25.4)
doc = fitz.open()
text_ops = []

def stanzas(p):
    return [[p['lines'][ord(c)-65] for c in seq] for seq in ORDER]

def page():
    p = doc.new_page(width=W, height=H)
    p.draw_rect(p.rect, color=None, fill=PAPER)
    return p

def put(p, x, y, txt, size=12, font='Song', ink=INK):
    text_ops.append((p.number, x, y, txt, size, font, ink))

def rule(p, y, x1=40, x2=379, color=RULE):
    p.draw_line((x1,y), (x2,y), color=color, width=.6)

def foot(p, label):
    rule(p, 552)
    put(p,40,571,label,9,'Hei',MUTED)
    put(p,361,571,f'{p.number+1:02d}',10,'Hei',MUTED)

def wrap(p, x, y, string, limit=26, size=12, step=19, font='Song', ink=INK):
    rows = textwrap.wrap(string, width=limit, break_on_hyphens=False)
    # 行首避开句读。
    for i in range(1,len(rows)):
        if rows[i][0] in '。！，、；」：':
            rows[i] = rows[i-1][-1]+rows[i]
            rows[i-1] = rows[i-1][:-1]
    for i,line in enumerate(rows):
        put(p,x,y+step*i,line,size,font,ink)
    return y+step*len(rows)

def art(p, rect):
    with fitz.open(ED/'yard.svg') as svg:
        with fitz.open('pdf',svg.convert_to_pdf()) as vector:
            p.show_pdf_page(rect,vector,0)

def cover():
    p=page()
    put(p,40,51,'停业前夜',11,'Hei',RUST)
    rule(p,63)
    put(p,37,142,'最后一筐',49)
    put(p,37,205,'床单',49)
    put(p,42,238,'洗衣房三首',16)
    art(p, fitz.Rect(18,275,405,502))
    foot(p,'中文联章诗')
    p=page()
    put(p,40,56,'读前',11,'Hei',RUST)
    put(p,39,116,'一夜，三次换手',26)
    wrap(p,40,157,'今晚过后，这间洗衣房就关了。最后一筐床单要在天亮前发还。',24,13,22)
    for i,poem in enumerate(POEMS):
        y=255+i*64
        rule(p,y-27)
        put(p,40,y,poem['clock'],14,'Hei',RUST)
        put(p,117,y,poem['title'],18)
        put(p,361,y,f'{3+i*2:02d}',11,'Hei',MUTED)
    rule(p,421)
    wrap(p,40,462,'每首占纸的一面。独读时先读完正面，再翻看背页。两个人朗读时，可各接一句相同的话。',25,12,20)
    foot(p,'最后一筐床单')

def poem_pages(poem):
    p=page()
    put(p,40,52,'洗衣房三首　／　'+poem['part'],10,'Hei',RUST)
    put(p,280,52,poem['time'],10,'Hei',MUTED)
    rule(p,65)
    put(p,38,111,poem['title'],30)
    for k,block in enumerate(stanzas(poem)):
        start=151+k*96
        for j,line in enumerate(block):
            put(p,50,start+j*18.5,line,14)
    foot(p,BOOK)
    p=page()
    put(p,40,52,'背页　／　'+poem['title'],10,'Hei',RUST)
    rule(p,65)
    put(p,39,108,'「这头你拿着。」',25)
    for i,k in enumerate((0,3)):
        yy=151+i*151
        put(p,40,yy,('第一节','第四节')[i],10,'Hei',RUST)
        put(p,99,yy,poem['voices'][i],14)
        block=stanzas(poem)[k]
        pivot=block.index(poem['lines'][2])
        for n,near in enumerate([block[pivot-1],block[pivot],block[pivot+1]]):
            put(p,51,yy+26+n*16,near,11,'Song',INK if n==1 else MUTED)
        wrap(p,40,yy+91,poem['turns'][i],28,11.5,17)
        rule(p,yy+128)
    put(p,40,467,'双声朗读',10,'Hei',RUST)
    wrap(p,40,493,poem['read'],28,11.5,18)
    foot(p,'句路　／　'+poem['part'])

def output_pdf():
    cover()
    for p in POEMS:
        poem_pages(p)
    font_dir=Path(os.getenv('NOTO_CJK_DIR','/usr/share/fonts/opentype/noto'))
    for name,basename in [('Song','Serif'),('Hei','Sans')]:
        font=TTFont(font_dir/f'Noto{basename}CJK-Regular.ttc',fontNumber=2)
        charset=''.join(op[3] for op in text_ops if op[5]==name)
        absent=sorted(set(charset)-{chr(n) for n in font.getBestCmap()})
        if absent:
            raise ValueError(f'字体缺字 {absent}')
        options=subset.Options()
        options.retain_gids=True
        fs=subset.Subsetter(options=options)
        fs.populate(text=charset)
        fs.subset(font)
        buf=io.BytesIO()
        font.save(buf)
        for p in doc:
            p.insert_font(fontname=name,fontbuffer=buf.getvalue())
    for pg,x,y,txt,s,f,c in text_ops:
        doc[pg].insert_text((x,y),txt,fontsize=s,fontname=f,color=c)
    doc.set_metadata({'title':BOOK,'subject':'洗衣房三首 · 中文联章诗'})
    doc.set_toc([[1,BOOK,1],[1,'读前',2]]+[[level,title,page_no] for i,p in enumerate(POEMS)
                     for level,title,page_no in [(1,p['title'],3+i*2),(2,'句路',4+i*2)]])
    doc.save(ED/'last-laundry.pdf', garbage=4, deflate=True, no_new_id=True)
    doc.close()

def reading_text():
    parts=[BOOK+'\n洗衣房三首']
    for p in POEMS:
        parts.append(p['part']+'　'+p['title']+'　'+p['time']+'\n\n'+'\n\n'.join('\n'.join(block) for block in stanzas(p)))
    (ED/'reading.txt').write_text('\n\n\n'.join(parts)+'\n')

def web():
    nav=''.join(f'<a href="#p{i}">{p["title"]}</a>' for i,p in enumerate(POEMS,1))
    content=[]
    for i,p in enumerate(POEMS,1):
        body=''.join('<p class="stanza">'+'<br>'.join(map(escape,b))+'</p>' for b in stanzas(p))
        notes=[]
        for k,v,t in zip((0,3),p['voices'],p['turns']):
            block=stanzas(p)[k]
            u=block.index(p['lines'][2])
            notes.append(f'<h3>{v}</h3><blockquote>'+'<br>'.join(block[u-1:u+2])+f'</blockquote><p>{t}</p>')
        content.append(f'<article id="p{i}"><header><span>洗衣房三首　／　{p["part"]}</span><time>{p["time"]}</time></header><h2>{p["title"]}</h2>{body}<details><summary>翻看《{p["title"]}》的背页</summary><section>'+''.join(notes)+f'<h3>双声朗读</h3><p>{p["read"]}</p></section></details></article>')
    css=(ROOT/'reader.css').read_text()
    html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><link rel="icon" href="data:,"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+BOOK+'</title><style>'+css+'</style><main><div class="intro"><div><p class="eyebrow">停业前夜　／　洗衣房三首</p><h1>'+BOOK+'</h1><p>最后一筐床单要在天亮前发还。</p></div><img alt="" src="yard.svg"></div><nav aria-label="诗目">'+nav+'</nav>'+''.join(content)+'<footer><a href="last-laundry.pdf">双面印刷本 PDF</a><a href="reading.txt">纯文本朗读本</a></footer></main></html>'
    (ED/'reader.html').write_text(html)

if __name__=='__main__':
    output_pdf()
    reading_text()
    web()
