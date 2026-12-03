"""Set the original poems as a twelve-page A5 reading copy. Requires PyMuPDF."""
from pathlib import Path
import random
import json

import fitz

ROOT = Path(__file__).resolve().parent
W, H = 419.53, 595.28
INK = (0.105, 0.17, 0.164)
PAPER = (0.986, 0.974, 0.934)
RED = (0.62, 0.219, 0.14)
SOFT = (0.32, 0.37, 0.33)
PALE = (0.88, 0.87, 0.79)
CJK = fitz.Font("cjk")
FACES = {
    "tiro": ("FSerif", "LiberationSerif-Regular.ttf"),
    "tiit": ("FItalic", "LiberationSerif-Italic.ttf"),
    "helv": ("FSans", "LiberationSans-Regular.ttf"),
    "hebo": ("FBold", "LiberationSans-Bold.ttf"),
}
LATIN = {key: fitz.Font(fontfile=str(ROOT / "fonts" / filename))
         for key, (_, filename) in FACES.items()}
CAST = (
    ("A", "The map seller", "卖图人"),
    ("E", "The bell keeper", "守铃人"),
    ("I", "The child", "孩子"),
    ("O", "The dock cook", "码头厨子"),
    ("U", "The bus driver", "司机"),
)
BOOK = "Five Windows on the Dock"


def put(page, x, y, text, size, face="tiro", color=INK):
    if face == "CJK":
        page.insert_font(fontname="CJK", fontbuffer=CJK.buffer)
    else:
        key = face
        face = FACES[key][0]
        page.insert_font(fontname=face, fontbuffer=LATIN[key].buffer)
    page.insert_text((x,y), text, fontsize=size, fontname=face, color=color)


def line(page, x1,y1,x2,y2,color=INK,width=0.7):
    page.draw_line((x1,y1), (x2,y2), color=color, width=width)


def polygon(page, coords, color):
    page.draw_polyline(coords + [coords[0]], color=color, fill=color, width=0.2)


def landscape():
    """An original continuous ink drawing, cut into windows on the title page."""
    art = fitz.open()
    p = art.new_page(width=350, height=154)
    p.draw_rect(p.rect, color=None, fill=(0.89, 0.88, 0.79))
    # Skyline, far bank, and reflected short cuts.
    skyline = [(0,68),(21,67),(38,65),(42,66),(47,61),(54,62),(56,59),(68,63),
        (88,64),(104,61),(116,65),(130,64),(142,68),(153,65),(168,67),(179,63),
        (192,66),(208,63),(225,63),(235,59),(244,62),(252,57),(272,62),(292,60),
        (301,62),(323,58),(350,60),(350,72),(0,72)]
    polygon(p,skyline,SOFT)
    rng = random.Random(105)
    for _ in range(285):
        y = rng.uniform(75,153)
        x = rng.uniform(-3,350)
        length = rng.uniform(1,14)*(0.3 + (y-60)/90)
        line(p,x,y,min(x+length,350),y+rng.uniform(-0.9,0.5), SOFT, rng.uniform(0.18,0.55))
    # Two runs of planks leave a narrow broken span in the foreground.
    for x in [8,43,81,115,222,256,309,342]:
        polygon(p,[(x,94),(x+4,94),(x+3,137),(x+0.5,140)],INK)
    polygon(p,[(0,90),(113,90),(133,95),(128,98),(106,95),(0,95)],INK)
    polygon(p,[(156,92),(174,89),(350,89),(350,95),(178,95),(157,98)],INK)
    for x in range(2,109,8):
        line(p,x,90,x+1,93,PALE,0.5)
    for x in range(175,351,9):
        line(p,x,90,x-1,93,PALE,0.5)
    # Bell frame and pull.
    line(p,52,91,52,50,INK,2)
    line(p,68,91,68,50,INK,2)
    line(p,50,49,70,49,INK,2)
    line(p,60,49,60,54,INK,0.8)
    polygon(p,[(56,61),(57,56),(59,54),(62,54),(64,57),(65,61)],INK)
    line(p,62,61,64,85,INK,0.6)
    # Floating hat and its band.
    p.draw_oval((135,111,151,114),color=RED,fill=RED,width=.6)
    polygon(p,[(139,111),(140,107),(146,107),(148,111)],RED)
    # Shed, stove pipe, and coach on the far end.
    polygon(p,[(227,89),(227,73),(240,67),(256,72),(256,89)],INK)
    polygon(p,[(244,68),(244,58),(247,58),(247,70)],INK)
    p.draw_rect((233,76,242,87),color=None,fill=PALE)
    p.draw_rect((281,76,320,86),color=INK,fill=INK)
    for x in range(285,316,6):
        p.draw_rect((x,78,x+4,81),color=None,fill=PALE)
    for x in [289,313]:
        p.draw_circle((x,86),2.5,color=INK,fill=INK)
    return art


def background(doc):
    p=doc.new_page(width=W,height=H)
    p.draw_rect(p.rect,color=None,fill=PAPER)
    return p


def chrome(p, n, label):
    put(p,31,29,"FIVE WINDOWS ON THE DOCK",8,"hebo",SOFT)
    put(p,281,29,label,8,"helv",SOFT)
    line(p,31,39,388,39,SOFT,0.45)
    line(p,31,552,388,552,SOFT,0.45)
    put(p,31,571,"五扇元音窗",8,"CJK",SOFT)
    put(p,373,571,f"{n:02}",8,"hebo",SOFT)


def chinese_block(p,x,y,text,size=12,limit=343,leading=19):
    # Chinese-language notes; prohibit closing punctuation at the start of a line.
    while text:
        end=1
        while end<len(text) and CJK.text_length(text[:end+1], fontsize=size)<=limit:
            end+=1
        if end < len(text) and text[end] in "，。；、！？）》」：":
            end-=1
        if text[end-1] in "《（「":
            end-=1
        put(p,x,y,text[:end],size,"CJK")
        text=text[end:]
        y+=leading
    return y


def counterpoints(doc, toc):
    score = json.loads((ROOT/"reading-score.json").read_text(encoding="utf-8"))
    voices = "AEIOU"
    for page_no, scene in enumerate(score, 7):
        page = background(doc)
        chrome(page, page_no, "COUNTERPOINT")
        put(page, 32, 87, scene["title"], 30, "tiit")
        put(page, 33, 115, scene["caption"], 13, "CJK", RED)
        put(page, 33, 141, "左栏标出原篇页码和节次，点按可回到该行。", 9, "CJK", SOFT)
        y = 178
        for v, first, last in scene["excerpts"]:
            source = (ROOT/"poems"/f"{v.lower()}.txt").read_text(encoding="utf-8").splitlines()
            excerpt = source[first-1:last]
            if not excerpt or "" in excerpt:
                raise ValueError(f"Empty excerpt in {v} {first}–{last}")
            body_page = voices.index(v)+2
            stanza = 1+source[:first-1].count("")
            put(page, 33, y+1, v, 20, "tiit", RED)
            put(page, 53, y, f"{body_page:02} / {stanza}", 7.5, "helv", SOFT)
            line(page, 88, y-12, 88, y+(len(excerpt)-1)*16+3, PALE)
            row_top = y-15
            for row in excerpt:
                put(page, 98, y, row, 13.6)
                y += 16
            start_y = 150+sum(20 if row else 10 for row in source[:first-1])
            page.insert_link({"kind":fitz.LINK_GOTO, "from":fitz.Rect(31,row_top,385,y-9),
                              "page":body_page-1,"to":fitz.Point(0,max(0,start_y-30))})
            y += 14
        line(page, 33, 468, 385, 468, SOFT, .45)
        chinese_block(page, 33, 489, scene["prompt"], 10.8, 349, 17)
        toc.append([1, scene["title"], page_no])


def evening(doc, toc):
    page = background(doc)
    chrome(page,10,"CODA")
    put(page,32,87,"At closing time",32,"tiit")
    put(page,33,114,"收摊以后 · 五人各添两行",13,"CJK",RED)
    y = 170
    for v, _, _ in CAST:
        first, last = (ROOT/"coda"/f"{v.lower()}.txt").read_text(encoding="utf-8").splitlines()
        put(page,33,y+10,v,25,"tiit",RED)
        put(page,79,y,first,15.6)
        put(page,79,y+21,last,15.6)
        y += 73
    toc.append([1,"At closing time / 尾声",10])


def main():
    doc=fitz.open()
    p=background(doc)
    put(p,31,40,"五扇元音窗",16,"CJK",RED)
    line(p,31,55,388,55,SOFT,0.6)
    put(p,29,126,"Five Windows",53)
    put(p,32,174,"on the Dock",51,"tiit")
    put(p,33,206,"A poem for five voices",15,"tiro",SOFT)
    art=landscape()
    for i,(v,*_) in enumerate(CAST):
        x=34 + i*72
        p.show_pdf_page(fitz.Rect(x,270,x+63,424),art,0,clip=fitz.Rect(i*70,0,i*70+63,154))
        put(p,x+23,453,v,21,"tiit",RED)
    line(p,31,506,388,506,SOFT,0.55)
    put(p,33,533,"一座码头，五个人，各自认领一个元音。",11,"CJK")
    put(p,33,554,"正文 02–06    /    对读与尾声 07–10    /    编者手记 11–12",9,"CJK",SOFT)
    toc=[[1,BOOK,1]]
    for n,(v,title,zh) in enumerate(CAST,2):
        p=background(doc)
        chrome(p,n,"THE FIVE VOICES")
        put(p,32,111,v,65,"tiit",RED)
        put(p,109,83,title,24)
        put(p,110,105,zh,11,"CJK",SOFT)
        y=150
        for row in (ROOT / "poems" / f"{v.lower()}.txt").read_text(encoding="utf-8").splitlines():
            if not row:
                y+=10
            else:
                size=15.6
                if LATIN["tiro"].text_length(row,fontsize=size)>349:
                    raise ValueError(f"Long line in {v}: {row}")
                put(p,42,y,row,size)
                y+=20
        if y>543:
            raise ValueError(f"Poem {v} exceeds one page")
        toc.append([1,f"{v} / {title}",n])
    counterpoints(doc,toc)
    evening(doc,toc)
    p=background(doc)
    chrome(p,11,"EDITOR'S NOTES")
    put(p,32,87,"After the third bell",32,"tiit")
    put(p,33,113,"读过五篇以后",14,"CJK",RED)
    notes=[
        ("A   /   那顶帽子","卖图的父亲会把整个运河画进纸里。木板弹起时，他偏偏抓住了会浮的帽子。结尾由孩子在图上划出一道疤，这次由走过栈桥的人校图。"),
        ("E   /   第七级台阶","守铃人用值班簿的复数 we 说话。平时用不到的第七级台阶通向铃。三次拉绳、三道勒痕、纸上三点水，最后一笔该怎样收费？"),
        ("I   /   两只拳头","落水的孩子听见金属响，把烂泥当成能游的水。先抓到针织物，扯裂它，再抓住皮肤。两条胫骨都还在；指间粉色的线头说明是谁抓过谁。"),
        ("O   /   一把汤匙","厨子平时敲锅叫人吃饭。他辨出另一种三连响，放下汤匙。一个脚上只有袜子的人、钩上的冷靴、两个人吹汤；他只记能用得着的东西。"),
        ("U   /   误点","司机嫌泥绊住车，接着看见泥里冒出拇指。Jump 是她催自己，还是喊孩子？袖口扯破，她让孩子抓她的拇指。最后两行交换了母亲与泥的位置：这团泥会回抱。"),
    ]
    y=150
    for label,para in notes:
        put(p,33,y,label,12,"CJK",RED)
        y=chinese_block(p,33,y+20,para,10.6,348,16)+14
    assert y<554,y
    toc.append([1,"读过五篇以后",11])
    p=background(doc)
    chrome(p,12,"EDITOR'S NOTES")
    put(p,32,87,"The letters allowed",32,"tiit")
    put(p,33,113,"读本与校勘",14,"CJK",RED)
    blocks=[
        ("01   /   读出声","五个人说的是同一刻，却没有一个共有的词。报时的是铃还是锅？先只读 E 与 O 的第二节，再读 I 听到铃声停下的几行。"),
        ("02   /   怎样数","按 A、E、I、O、U 分篇。每个词至少有一个本篇元音；另四个元音和 Y 一律禁用。大小写等同。数的是拼写，英文念法照常。页眉、标题、角色名与这些手记都在正文之外。"),
        ("03   /   字的边界","只准英文字母、词内直撇号、空格、换行及规定标点。连字符、数字、缩略首字母、补字省拼均不用。正常缩合与所有格保留完整拼写。专名、拟声、引语与亲称同样过检。"),
        ("04   /   查到原稿","五篇在 poems/，尾声在 coda/。edition/ 中两份 TSV 按原稿列出每个词、行列和元音。行列从 1 起，空行也算。对读页只重排原句，保持各自声部。"),
    ]
    y=157
    for label,para in blocks:
        put(p,33,y,label,12,"CJK",RED)
        y=chinese_block(p,33,y+22,para,11,348,17)+20
    assert y<552,y
    toc.append([1,"读本与校勘",12])
    doc.set_toc(toc)
    doc.set_metadata({"title":BOOK+" / 五扇元音窗","subject":"A constrained verse cycle in five voices","author":"五扇元音窗创作组"})
    doc.subset_fonts()
    doc.save(ROOT / "edition" / "five-windows.pdf",garbage=4,deflate=True)
    print("Wrote edition/five-windows.pdf (12 pages, A5).")


if __name__=="__main__":
    main()
