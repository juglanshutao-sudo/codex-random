"""Build the two editions from original Chinese text and vector plates."""
from io import BytesIO
import json
import os
from pathlib import Path
import string
from reading import html_edition
import pymupdf as pdf
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from plates import W,H,DARK,BLUE,FAINT,PALE,RUST,WHITE,line,box,plate

ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT/"book"
STORY=json.loads((BOOK/"story.json").read_text())
VOICES=STORY["voices"]
FONTDIR=Path(os.environ.get("GUTTER_FONT_DIR","/usr/share/fonts/opentype/noto"))
FONTS={}
SIZES={}
CLOSE="。，、？！：；」】）》…"
OPEN="「（《【"
TURN="摊开旋转半圈，读对页，再从另一封面开始。"
SCREEN_TURN="从书签选另一封面，或到末页看两端相接。"
CENTER="两端接合时"
SEAM_DESC="正中红线在折痕两侧相接。窗外的手拉绳，窗内的牌撞杯。"


def prepare_fonts(extra_text=""):
    source="".join(p.read_text() for p in (BOOK/"story.json",Path(__file__), Path(__file__).with_name("plates.py")))
    for alias,file in (("serif","NotoSerifCJK-Regular.ttc"),("sans","NotoSansCJK-Regular.ttc")):
        font=TTFont(FONTDIR/file,fontNumber=2,recalcTimestamp=False)
        sub=subset.Subsetter()
        sub.populate(text=source+string.printable+extra_text)
        sub.subset(font)
        # Rebuild the CID-keyed CFF outlines as a small TrueType font. The
        # portable PDF identity mapping then indexes glyphs unambiguously.
        fb=FontBuilder(font["head"].unitsPerEm,isTTF=True)
        glyph_order=font.getGlyphOrder()
        fb.setupGlyphOrder(glyph_order)
        fb.setupCharacterMap(font.getBestCmap())
        original=font.getGlyphSet()
        outlines={}
        for glyph_name in glyph_order:
            pen=TTGlyphPen(None)
            original[glyph_name].draw(Cu2QuPen(pen,max_err=1.1,reverse_direction=True))
            outlines[glyph_name]=pen.glyph()
        fb.setupGlyf(outlines)
        fb.setupHorizontalMetrics(font["hmtx"].metrics)
        fb.setupHorizontalHeader(ascent=font["hhea"].ascent,descent=font["hhea"].descent)
        family="Gutter "+alias.title()
        fb.setupNameTable({"familyName":family,"styleName":"Regular","psName":family.replace(" ",""),
                           "uniqueFontIdentifier":family+"-1","fullName":family,
                           "copyright":font["name"].getDebugName(0) or ""})
        fb.setupOS2(sTypoAscender=font["OS/2"].sTypoAscender, sTypoDescender=font["OS/2"].sTypoDescender,
                    usWinAscent=font["OS/2"].usWinAscent,usWinDescent=font["OS/2"].usWinDescent)
        fb.setupPost();fb.setupMaxp()
        fb.font.recalcTimestamp=False
        fb.font["head"].created=fb.font["head"].modified=3700000000
        buf=BytesIO()
        fb.font.save(buf)
        FONTS[alias]=buf.getvalue()
        SIZES[alias]=pdf.Font(fontbuffer=FONTS[alias])


def txt(p,x,y,t,size=11,font="sans",ink=DARK):
    name="Gutter"+font
    p.insert_font(fontname=name,fontbuffer=FONTS[font])
    p.insert_text((x,y),t,fontsize=size,fontname=name,color=ink)


def para(p,x,y,text,width,size=13,leading=22,font="serif",ink=DARK):
    rows=[]; row=""
    for c in text:
        if row and SIZES[font].text_length(row+c,fontsize=size)>width:
            if c in CLOSE:
                row+=c
                continue
            tail=""
            if row[-1] in OPEN: row,tail=row[:-1],row[-1]
            rows.append(row)
            row=tail
        row+=c
    if row: rows.append(row)
    for row in rows:
        txt(p,x,y,row,size,font,ink);y+=leading
    return y


def header(p,voice,k):
    txt(p,35,40,voice["en"],8,"sans",BLUE)
    n=f"{voice['id']} / {k:02d}"
    txt(p,W-71,40,n,9,"sans",BLUE)
    line(p,(35,51),(W-35,51),c=FAINT,w=.7)


def cover(p,v,screen):
    header(p,v,0)
    txt(p,35,86,"候车室失物簿",10,"sans",BLUE)
    txt(p,33,146,STORY["title"],36,"serif")
    txt(p,36,175,STORY["subtitle"],17,"serif",BLUE)
    txt(p,36,216,v["cover"],21,"serif",RUST)
    plate(p,"cover"+v["id"],txt)
    txt(p,35,461,v["name"]+"手记",11,"sans",BLUE)
    para(p,35,490,v["opening"],346,13,21)
    line(p,(35,543),(W-35,543),c=FAINT,w=.6)
    if not screen:txt(p,35,564,"从这扇窗往里读",10,"sans",BLUE)


def interior(p,v,item,k,screen):
    header(p,v,k)
    txt(p,35,83,item["time"]+"   /   "+v["name"],11,"sans",BLUE)
    txt(p,32,127,item["title"],30,"serif")
    plate(p,item["art"],txt)
    y=369 if k==5 else 339
    txt(p,35,y,"物证 "+item["obj"],9,"sans",RUST)
    txt(p,35,y+18,item["caption"],10,"sans",BLUE)
    end=para(p,35,y+55,item["body"],346,13.2,22)
    assert end<=540,(v["id"],k,end)
    line(p,(35,544),(W-35,544),c=FAINT,w=.6)
    if not screen:
        txt(p,35,564,TURN if k==5 else v["cover"],9.8,"sans",BLUE)


def masters(screen):
    doc=pdf.open()
    for v in VOICES:
        cover(doc.new_page(width=W,height=H),v,screen)
        for k,item in enumerate(v["pages"],1):
            interior(doc.new_page(width=W,height=H),v,item,k,screen)
    return doc


def physical_index(n):
    return n-1 if n<=6 else 18-n


def imposition(src):
    doc=pdf.open()
    for i in range(3):
        for a,b in [(12-2*i,1+2*i),(2+2*i,11-2*i)]:
            p=doc.new_page(width=2*W,height=H)
            for col,n in enumerate((a,b)):
                p.show_pdf_page(pdf.Rect(col*W,0,(col+1)*W,H),src,physical_index(n),rotate=180 if n>6 else 0)
            # Fold ticks terminate at the edges; there is no cutting or trimming.
            for y0,y1 in ((6,13),(H-13,H-6)):
                line(p,(W,y0),(W,y1),c=FAINT,w=.7)
    return doc


def summary(d):
    p=d.new_page(width=2*W,height=H)
    txt(p,35,47,"HOURS IN THE GUTTER   /   04:19",10,"sans",BLUE)
    txt(p,33,105,CENTER,34,"serif")
    txt(p,36,134,SEAM_DESC,13,"sans",BLUE)
    detail=pdf.open()
    for art in ("inside","outside"):
        plate(detail.new_page(width=W,height=H),art,txt)
    for col in range(2):
        footprint=pdf.Rect(W*col,0,W*(col+1),H)
        p.show_pdf_page(footprint,detail,col,rotate=180*col)

    line(p,(W,175),(W,267),c=FAINT,w=.6)
    line(p,(W,326),(W,364),c=FAINT,w=.6)
    line(p,(35,393),(2*W-35,393),c=FAINT,w=.8)
    for col,v in enumerate(VOICES):
        x=35+col*W
        txt(p,x,427,v["name"]+"   /   "+v["pages"][-1]["title"],12,"sans",RUST)
        para(p,x,462,v["pages"][-1]["body"],W-75,13,21)


def link(p,x,y,width,label,target):
    # Every action is visible as underlined text, with a larger touch target.
    ink=BLUE
    txt(p,x,y,label,10,"sans",ink)
    w=SIZES["sans"].text_length(label,fontsize=10)
    line(p,(x,y+3),(x+w,y+3),c=ink,w=.7)
    p.insert_link({"kind":pdf.LINK_GOTO,"from":pdf.Rect(x-4,y-19,x+width-4,y+10),
                   "page":target,"to":pdf.Point(0,0),"zoom":0})


def add_reader_links(doc):
    for i in range(12):
        p=doc[i];k=i%6;side=i//6;other=1-side
        other_name=("夜班","清晨")[other];own_name=("夜班","清晨")[side]
        if k==0:
            actions=[("读"+own_name+"手记",i+1),("换到"+other_name+"封面",6*other),("看中央合页",12)]
        elif k<5:
            actions=[("上一页",i-1),("下一页",i+1),("换到"+other_name+"封面",6*other)]
            obj=VOICES[side]["pages"][k-1]["obj"]
            j=next(j for j,r in enumerate(VOICES[other]["pages"],1) if r["obj"]==obj)
            link(p,282,339,101,"对读"+other_name+"物证 "+obj,6*other+j)
        else:
            actions=[("重读上一页",i-1),("看中央合页",12),("换到"+other_name+"封面",6*other)]
        for x,(label,target) in zip((35,160,285),actions):
            link(p,x,565,104,label,target)
    last=doc[12]
    for col,side in enumerate(VOICES):
        x=35+col*W;short=("夜班","清晨")[col]
        link(last,x,561,150,"重读"+short+"最后一页",6*col+5)
        link(last,x+175,561,150,"回到"+short+"封面",6*col)


def accessible():
    out=[STORY["title"]+" / "+STORY["subtitle"],"",
         "全书文字版。可搜索「第一封面」「第二封面」选择入口。每段依次给出时间、标题、正文与图版说明。两路都读到四点十九分后，请读「中央合页」。",""]
    for i,v in enumerate(VOICES):
        out.extend([["第一封面","第二封面"][i]+"　"+v["cover"],v["name"]+"手记",v["opening"],
                    "封面图。"+v["cover_alt"],""])
        for k,r in enumerate(v["pages"],1):
            out.extend([f"{v['id']}{k}　{r['time']}　{r['title']}",r["body"],
                        "物证 "+r["obj"]+"。"+r["caption"],"图版。"+r["alt"],""])
        out.extend(["这里到达中央。可直接读中央合页，也可回到另一封面阅读。",""])
    out.extend(["中央合页　"+CENTER,SEAM_DESC,
                "夜班员听见的“叮”和清洁员听见的“叮”是同一次试拉。窗外的人最后听见值班员抖开了一张旧报纸。",""])
    (BOOK/"full-text.txt").write_text("\n".join(out))


def save(d,path,title):
    d.set_metadata({"title":title,"author":"Hours in the Gutter / 原创艺术家书","subject":"双端倒装书"})
    d.set_language("zh-CN")
    d.save(path,garbage=4,deflate=True,clean=True,no_new_id=True)


def make():
    prepare_fonts()
    print_master=masters(False)
    press=imposition(print_master)
    screen=masters(True)
    summary(screen)
    add_reader_links(screen)
    screen.set_toc([[1,"夜间值班员 · 留在里面的人",1],[1,"清晨清洁员 · 站在外面的人",7],[1,"中央合页 · 两端接合时",13]])
    save(screen,BOOK/"reader.pdf",STORY["title"]+" · 屏读版")
    save(press,BOOK/"three-sheets.pdf",STORY["title"]+" · 三张纸")
    accessible()
    html_edition(STORY,BOOK)


if __name__=="__main__":
    make()
