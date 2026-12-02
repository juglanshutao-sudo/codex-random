"""Lay out the editable rehearsal score as deterministic A4 PDFs and UTF-8 libretti."""
import argparse
import io
import os
from pathlib import Path

import fitz
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from rehearsal import ROOT, ROLES, as_text, compile_score, load, part
from pickup import after_join

W, H = 595.276, 841.89
INK = (0.12, 0.13, 0.12)
MUTE = (0.29, 0.31, 0.29)
RUST = (0.57, 0.18, 0.10)
LIGHT = (0.79, 0.78, 0.74)
WASH = (0.968, 0.952, 0.915)
DARK = (0.17, 0.20, 0.18)
PAPER = (1, 1, 1)
ROMAN = ["一", "二", "三"]
DEFAULT_FONTS = Path("/usr/share/fonts/opentype/noto")


def get_fonts(corpus):
    fonts = {}
    for name, file in (("Song", "NotoSerifCJK-Regular.ttc"), ("Hei", "NotoSansCJK-Regular.ttc")):
        path = Path(os.environ.get("CJK_FONT_DIR", DEFAULT_FONTS)) / file
        # The Simplified Chinese face is face 2 in the Noto CJK collection.
        font = TTFont(path, fontNumber=2, recalcTimestamp=False)
        cmap = {c:g for c,g in font.getBestCmap().items() if chr(c) in corpus}
        glyphs = font.getGlyphSet()
        order = [".notdef", *sorted(set(cmap.values()) - {".notdef"})]
        outlines = {}
        for glyph_name in order:
            pen = TTGlyphPen(None)
            glyphs[glyph_name].draw(Cu2QuPen(pen, 1, reverse_direction=True))
            outlines[glyph_name] = pen.glyph()
        builder = FontBuilder(font["head"].unitsPerEm)
        builder.setupGlyphOrder(order)
        builder.setupCharacterMap(cmap)
        builder.setupGlyf(outlines)
        builder.setupHorizontalMetrics({g:font["hmtx"][g] for g in order})
        builder.setupHorizontalHeader(ascent=font["hhea"].ascent,descent=font["hhea"].descent)
        builder.setupNameTable({"familyName":"Closing Score "+name, "styleName":"Regular",
                                "psName":"ClosingScore-"+name, "fullName":"Closing Score "+name})
        builder.setupOS2(sTypoAscender=880, sTypoDescender=-120, usWinAscent=1160, usWinDescent=288)
        builder.setupPost()
        builder.font["head"].created = builder.font["head"].modified = 2082844800
        builder.font.recalcTimestamp = False
        stream = io.BytesIO()
        builder.save(stream)
        fonts[name] = fitz.Font(fontbuffer=stream.getvalue())
    return fonts


class Sheet:
    def __init__(self, doc, fonts):
        self.page = doc.new_page(width=W, height=H)
        self.fonts = fonts

    def text(self, x, y, content, size=12, *, serif=False, color=INK, limit=None):
        font = self.fonts["Song" if serif else "Hei"]
        width = font.text_length(content, fontsize=size)
        if limit is not None and width > limit:
            size *= limit / width
        if size < 8:
            raise ValueError(f"文字过长，无法按可读字号排印：{content}")
        if x + font.text_length(content, fontsize=size) > W-22:
            raise ValueError(f"文字越出右侧留白：{content}")
        writer = fitz.TextWriter(self.page.rect)
        writer.append((x, y), content, font=font, fontsize=size)
        writer.write_text(self.page, color=color)

    def line(self, x1, y1, x2, y2, color=LIGHT, width=0.55):
        self.page.draw_line((x1,y1), (x2,y2), color=color, width=width)

    def fill(self, x, y, w, h, color):
        self.page.draw_rect((x,y,x+w,y+h), color=None, fill=color)


def woodcut(s, scene):
    """Three original small relief-print studies of the lintel, paper, and roll."""
    x, y = 445, 62
    if scene == 1:
        s.fill(x+12,y+2,17,71,DARK)
        s.fill(x+35,y+2,5,71,RUST)
        for a, z in ((12,15),(27,23),(40,11),(55,30),(65,13)):
            s.line(x+12,y+a,x+12+z,y+a-2, PAPER if z<18 else RUST,1.2)
        s.line(x+1,y+73,x+74,y+73,DARK,1)
    elif scene == 2:
        sheet = s.page.new_shape()
        points=[(x+6,y+21),(x+70,y+4),(x+73,y+62),(x+12,y+76),(x+6,y+21)]
        sheet.draw_polyline(points)
        sheet.finish(color=DARK, fill=WASH,width=.8)
        sheet.commit()
        for i in range(24):
            offset = (i*7)%9
            s.line(x+16+offset,y+29+i*1.4,x+56+(i*5)%8,y+20+i*1.4,MUTE,.38)
        s.line(x-1,y+50,x+81,y+29,RUST,1.8)
    else:
        s.line(x+4,y+67,x+77,y+12,DARK,3.2)
        p=s.page.new_shape()
        p.draw_polyline([(x+13,y+48),(x+60,y+13),(x+75,y+30),(x+28,y+66)])
        p.finish(color=DARK, fill=WASH,width=.9)
        p.commit()
        for j in range(3):
            s.page.draw_oval((x+11+j*2,y+47+j*2,x+29-j*2,y+67-j*2),color=RUST,width=.7)
        s.line(x+31,y+51,x+66,y+26,MUTE,.5)


def furniture(s, book, edition, page):
    s.text(38,35,book["title"],13,serif=True)
    s.text(393,34,edition,10,color=MUTE)
    s.line(38,45,557,45,DARK,.8)
    s.line(38,792,557,792,DARK,.7)
    s.text(38,812,f'一拍约 {60/book["bpm"]:.2f} 秒   /   {book["bpm"]} 拍每分钟',9,color=MUTE)
    s.text(388,812,page,9,color=MUTE)


def phrase(s, x, y, e, size=13, width=214):
    s.text(x,y,f'{e.beat:03}',8.5,color=MUTE)
    if e.kind=="rest":
        s.text(x+24,y,f'休 {e.n} 拍',10,color=MUTE)
    else:
        s.text(x+24,y,e.text,size,serif=True,limit=width-42)
        s.text(x+width-15,y,str(e.n),9,color=MUTE)


def source_events(block, role):
    return [e for e in part(block,role) if e.kind in ("say","rest")]


def entry_band(s, block, y):
    caller = {"A":"店","B":"客"}[block.anchor["voice"]]
    call, breath, together = block.events[-3:]
    s.fill(38,y,519,59,WASH)
    s.fill(38,y,3,59,RUST)
    s.text(50,y+20,f'{call.beat:03}   {caller}发令  {call.text}  {call.n} 拍',11,color=RUST)
    s.text(50,y+43,f'{breath.beat:03}   两人吸一拍',10,color=MUTE)
    s.text(312,y+20,f'{together.beat:03}   齐读  /  {together.n} 拍',9,color=RUST)
    s.text(311,y+46,together.text,21,serif=True)


def full_page(s, book, blocks, sn, variant):
    scene = book["scenes"][sn-1]
    furniture(s,book,"双人总谱   /   "+("变奏" if variant else "原谱"),f'总谱   /   第 {sn} 页，共 {len(book["scenes"])} 页')
    s.text(38,79,"第"+ROMAN[sn-1]+"场   /   "+scene["place"],12,color=RUST)
    s.text(36,133,scene["title"],46,serif=True)
    woodcut(s,sn)
    s.text(38,167,scene["direction"],12,serif=True)
    for j,b in enumerate(blocks):
        top = 196 + 247*j
        key=b.anchor["id"]
        s.line(38,top,557,top,DARK,.75)
        s.text(38,top+24,"会合 "+key,13,color=RUST)
        s.text(129,top+23,"店  /  关店的人",11)
        s.text(375,top+23,"客  /  迟来的客人",11)
        s.line(38,top+34,557,top+34,LIGHT,.55)
        s.line(297,top+36,297,top+163,LIGHT,.5)
        voices=[source_events(b,r) for r in ROLES]
        starts=sorted({e.beat for v in voices for e in v})
        offset=(100/max(1,len(starts)-1)) if len(starts)>1 else 0
        for col, row in enumerate(voices):
            for e in row:
                phrase(s,[40,309][col],top+55+starts.index(e.beat)*min(offset,32),e,14,246)
        entry_band(s,b,top+166)
    s.line(38,692,557,692,LIGHT,.7)
    s.text(38,716,"读谱",12,color=RUST)
    s.text(93,716,"左端三位数是全剧起拍，句末数字是拍长。同拍不同句重叠，各读各的。",10.5)
    s.text(93,738,"店轻叩四拍后两人入场。每次发令收音后，两人一起吸一拍，再齐读。",10.5)
    s.text(93,760,"走丢就说「停」。店报会合号，客复报同号，再由该栏发令人重说提示词。",10.5)


def small_block(s,b,role,x,y):
    call, breath, together=b.events[-3:]
    s.text(x,y,"会合 "+b.anchor["id"],10,color=RUST)
    for k,e in enumerate(source_events(b,role)):
        phrase(s,x,y+23+20*k,e,13,244)
    call_kind="发令" if role==call.role else "听令"
    s.fill(x,y+90,244,49,WASH)
    s.fill(x,y+90,2.3,49,RUST)
    s.text(x+7,y+107,f'{call.beat:03}   {call_kind}  {call.text}  {call.n} 拍',10.7,color=RUST)
    s.text(x+7,y+128,f'{breath.beat:03} 吸 1 拍',9,color=MUTE)
    s.text(x+66,y+128,f'{together.beat:03} 齐',9,color=RUST)
    s.text(x+101,y+130,together.text,15,serif=True)
    s.text(x+212,y+128,f'{together.n} 拍',9,color=MUTE)


def part_page(s,book,blocks,role,variant):
    furniture(s,book,"单人分谱   /   "+("变奏" if variant else "原谱"),"分谱 "+role+"   /   全剧一张")
    s.text(36,103,book["voices"][role],36,serif=True)
    s.text(423,99,"店  /  A" if role=="A" else "客  /  B",17,color=RUST)
    s.text(38,126,"开场由店轻叩四拍。每场先读左段，再读右段。左端是起拍，句末是拍长。",11)
    s.text(38,144,"发令人说提示词。词落下，两人吸一拍、齐读，接下一段。",11)
    s.text(38,165,"走丢就说「停」。店报会合号，客复报同号。",11.5,color=RUST)
    s.text(38,182,"两人找到该栏，照「发令」「听令」重接。若报号不同，先对号再开口。",11)
    for i,scene in enumerate(book["scenes"],1):
        top=195+(i-1)*197
        s.line(38,top,557,top,DARK,.9)
        s.text(38,top+27,"第"+ROMAN[i-1]+"场",11,color=RUST)
        s.text(108,top+28,scene["title"],19,serif=True)
        s.text(412,top+25,scene["place"],10,color=MUTE)
        for j,b in enumerate(block for block in blocks if block.scene==i):
            small_block(s,b,role,38+270*j,top+48)



def practice_page(s,book,blocks,variant):
    furniture(s,book,"伙伴练习页   /   "+("变奏" if variant else "原谱"),"会合练习   /   全剧一张")
    s.text(36,107,"听词接句",36,serif=True)
    s.text(38,137,"发令者持本页。挑一格，只念红色提示词。伙伴拿自己的分谱，报会合号。",11.5)
    s.text(38,159,"对号后重说提示。一起吸一拍、齐读，再让伙伴独自接回下面给出的第一步。",11.5)
    s.text(38,180,"报错或漏听就停下，由店报号，客复报，再试。交换角色，每人做三次。",11.5)
    # Start in the middle, alternate the caller, and never rehearse in page order.
    order=[3,0,1,5,4,2]
    for position,index in enumerate(order):
        b=blocks[index]
        call,breath,shared=b.events[-3:]
        receiver="B" if call.role=="A" else "A"
        x=38+270*(position%2)
        y=207+190*(position//2)
        s.line(x,y,x+248,y,DARK,.9)
        roles="店发，客听" if call.role=="A" else "客发，店听"
        s.text(x,y+22,f'{roles}   /   {book["scenes"][b.scene-1]["title"]}',10,color=MUTE)
        s.text(x,y+60,call.text,26,serif=True,color=RUST)
        s.text(x,y+85,f'核对会合 {b.anchor["id"]}   /   提示占 {call.n} 拍',10)
        s.fill(x,y+98,248,41,WASH)
        s.text(x+7,y+115,f'{breath.beat:03} 吸一拍    {shared.beat:03} 齐读',9,color=MUTE)
        s.text(x+7,y+132,f'{shared.text}  {shared.n} 拍',12.5,serif=True)
        nxt=after_join(blocks,b,receiver)
        step="全剧收声。" if nxt is None else f'{nxt.beat:03}  '+("休" if nxt.kind=="rest" else nxt.text)+f'  {nxt.n} 拍'
        s.text(x,y+157,"听令者接回",9,color=MUTE)
        s.text(x,y+177,step,12,serif=True,limit=247)


def build(src, dest):
    book=load(src)
    corpus = Path(src).read_text() + Path(__file__).read_text() + "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "，。第共页息" 
    fonts=get_fonts(corpus)
    for variant,dirname in ((False,"standard"),(True,"variation")):
        blocks=compile_score(book,variant)
        folder=dest/dirname
        folder.mkdir(parents=True,exist_ok=True)
        for mode in ("A","B","parallel","interleaved","beats"):
            (folder/(mode+".txt")).write_text(as_text(book,blocks,mode),encoding="utf-8")
        for role in ("full","A","B","practice"):
            doc=fitz.open()
            if role=="full":
                for i in range(1,len(book["scenes"])+1):
                    full_page(Sheet(doc,fonts),book,[b for b in blocks if b.scene==i],i,variant)
            elif role=="practice":
                practice_page(Sheet(doc,fonts),book,blocks,variant)
            else:
                part_page(Sheet(doc,fonts),book,blocks,role,variant)
            doc.set_metadata({"title":book["title"]+" · "+role,"author":"Codex"})
            doc.save(folder/(role+".pdf"),no_new_id=True,garbage=4,deflate=True)
            doc.close()


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--score",type=Path,default=ROOT/"score.json")
    ap.add_argument("--out",type=Path,default=ROOT/"edition")
    args=ap.parse_args()
    build(args.score,args.out)
