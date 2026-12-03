"""Typeset the 24 A5 leaves and produce a flat, linked reading copy."""
import argparse
from pathlib import Path
import tempfile

import fitz
from fontTools import subset
from fontTools.ttLib import TTFont

from routes import (GATES, LEAVES, MS, PAGE, QUESTIONS, ROOT, STAMPS, VOICES,
                    all_routes, entry, next_leaf, validate)

W, H = 148 / 25.4 * 72, 210 / 25.4 * 72
def ink(v):
    return tuple(bytes.fromhex(v)[i] / 255 for i in range(3))

PAPER = ink('fbf8ef')
INK = ink('1b302e')
RUST = ink('9c3e2e')
MUTED = ink('52645c')
RULE = ink('a3aaa0')
BLUE = ink('2b5b79')
LIGHT = ink('e6e9dc')
BUFF = ink('e9dec3')
WHITE = (1, 1, 1)
TITLES = (
    ('桌上多了一间厨房', '指纹的旋儿', '两种蓝'),
    ('用指肚读路', '第七个凸点', '等一等'),
    ('打结处出门', '相反的一头', '不到一克'),
    ('给信加一个门', '从那扇门里', '第二栏'),
    ('纸上的风', '过夜的树', '两日都算'),
    ('太沉的句号', '预备好针线', '有与无'),
)
OBJECT_NOTES = ('复写纸的两面', '一排凸起的小点', '封口下的线头', '同一扇旧门', '半张旧渡票', '两孔之间的压痕')
SIGNATURE = ('阿绫  寄', '梅姨  收', '小曲  验')

class Book:
    def __init__(self, temp, font_dir):
        self.doc = fitz.open()
        for _ in range(24):
            self.doc.new_page(width=W, height=H)
        self.fonts = {}
        # Subset the original CJK fonts before embedding, including the complete
        # manuscript and every display literal. FontTools resolves the SC face.
        source = Path(__file__).read_text() + (ROOT / 'src/routes.py').read_text() + str(MS)
        all_chars = set(source) | set(chr(i) for i in range(32, 127))
        for key, fam, style in [('body', 'Serif', 'Regular'), ('big', 'Serif', 'Bold'), ('sans', 'Sans', 'Regular')]:
            font_path = font_dir / f'Noto{fam}CJK-{style}.ttc'
            if not font_path.is_file():
                raise SystemExit(f'缺少字体 {font_path}。可用 --font-dir 指向 Noto CJK TTC 文件夹。')
            font = TTFont(font_path, fontNumber=2)
            options = subset.Options()
            options.layout_features = []
            # CID-keyed CFF charsets retain their CID numbers after a glyph subset.
            options.retain_gids = True
            worker = subset.Subsetter(options=options)
            worker.populate(unicodes={ord(c) for c in all_chars})
            worker.subset(font)
            target = Path(temp) / f'{key}.otf'
            font.save(target)
            font.close()
            self.fonts[key] = target, fitz.Font(fontfile=str(target))
        self.links = []

    def page(self, num):
        return self.canvas(self.doc[num-1],num,PAPER)

    def canvas(self, page, num, paper):
        self.num = num
        self.pg = page
        self.rect(0, 0, W, H, fill=paper, pen=None)
        for key, (path, _) in self.fonts.items():
            self.pg.insert_font(fontname=key, fontfile=str(path))
        return self

    def t(self, x, y, s, size=11, font='body', color=INK, align='left'):
        width = self.fonts[font][1].text_length(s, fontsize=size)
        if align == 'center':
            x -= width/2
        if align == 'right':
            x -= width
        if x < 2 or x+width > W-2:
            raise ValueError(f'Page {self.num}: line overflows at {x}, {width}: {s}')
        self.pg.insert_text((x, y), s, fontname=font, fontsize=size, color=color)

    def line(self, x1, y1, x2, y2, pen=RULE, width=.6, dashes=None):
        self.pg.draw_line((x1,y1), (x2,y2), color=pen, width=width, dashes=dashes)

    def poly(self, points, pen=INK, width=1, fill=None, close=False):
        self.pg.draw_polyline(points, color=pen, width=width, fill=fill, closePath=close)

    def rect(self, x, y, w, h, fill=None, pen=RULE, width=.6):
        self.pg.draw_rect(fitz.Rect(x,y,x+w,y+h), color=pen, fill=fill, width=width)

    def circle(self, x, y, r, pen=INK, width=1, fill=None):
        self.pg.draw_circle((x,y), r, color=pen, width=width, fill=fill)
    
    def curve(self, p1, p2, p3, p4, color=INK, width=1):
        self.pg.draw_bezier(p1,p2,p3,p4,color=color,width=width)

    def link(self, x, y, w, h, page):
        self.links.append((self.num, fitz.Rect(x,y,x+w,y+h), page))

    def folio(self, section):
        self.line(28, 550, W-28, 550)
        self.t(28, 568, section, 9, 'sans', MUTED)
        self.t(W-28, 568, f'{self.num:02d} / 24', 10, 'sans', INK, 'right')

    def top(self, name):
        self.t(28, 36, '雁背里投递站', 10, 'sans', RUST)
        self.t(W-28, 36, name, 10, 'sans', MUTED, 'right')
        self.line(28, 46, W-28, 46)

    def save(self, target):
        for source, rect, dest in self.links:
            self.doc[source-1].insert_link({'kind': fitz.LINK_GOTO, 'from': rect, 'page': dest-1, 'to': fitz.Point(0,0)})
        self.doc.set_toc([[1,'退信签书',1],[1,'扉页 · 选一问',2],[1,'街区索引',3],[1,'门牌索引',4],
                          [1,'散页诗信',5], *[[2, f'{MS["pieces"][obj]["mark"]} · {TITLES[obj][v]}', p] for p,(obj,v) in enumerate(LEAVES,5)],
                          [1,'回邮戳索引',23],[1,'末班回执',24]])
        self.doc.set_metadata(dict(title='退信签书', author='雁背里投递站 · 原创诗信', subject='十八封诗信的纸上签书', keywords='诗信 签书 阅读游戏'))
        self.doc.set_language('zh-CN')
        target.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(target, deflate=True, garbage=4)
        self.doc.close()

def plan(b, x, y, z=1, color=MUTED):
    def path(coords):
        b.poly([(x+a*z,y+c*z) for a,c in coords],color,1*z)
    path([(0,0),(40,0),(40,13),(59,13),(59,0),(86,0),(86,56),(60,56)])
    path([(49,56),(0,56),(0,0)])
    path([(0,29),(23,29),(23,17)])
    path([(30,29),(45,29),(45,56)])
    path([(62,33),(86,33)])
    b.circle(x+13*z,y+11*z,5*z,color,.8*z)
    for i in range(4):
        b.line(x+(61+i*3)*z,y+43*z,x+(61+i*3)*z,y+53*z,color,.7*z)

def object_art(b, obj, x, y, z=1):
    def p(a,c): return x+a*z,y+c*z
    def line(a,c,d,e,pen=INK,w=1): b.line(*p(a,c),*p(d,e),pen,w*z)
    def circ(a,c,r,pen=INK,w=1,fill=None): b.circle(*p(a,c),r*z,pen,w*z,fill)
    def poly(points,pen=INK,w=1,fill=None,close=False): b.poly([p(*s) for s in points],pen,w*z,fill,close)
    if obj == 0:
        poly([(4,20),(72,7),(84,50),(15,63)],BLUE,1,BLUE,True)
        poly([(13,11),(82,16),(77,57),(9,51)],INK,1,BUFF,True)
        plan(b,*p(22,23),z*.5,BLUE)
        for i in range(3): line(62,34+i*4,72,35+i*4,BLUE,.7)
    elif obj == 1:
        poly([(6,13),(83,8),(86,51),(10,57)],MUTED,.8,LIGHT,True)
        pts=[(15+i*6,44) for i in range(4)]+[(35,36),(38,30),(44,28),(50,28),(56,28),(63,31),(70,33)]
        for a,c in pts:
            circ(a,c,1.4,MUTED,.7,INK)
            line(a+1,c+2,a+2,c+3,WHITE,.8)
        line(57,51,81,5,INK,1.2)
        line(78,11,80,7,PAPER,.45)
    elif obj == 2:
        b.curve(p(0,44),p(18,6),p(35,54),p(52,33),RUST,2*z)
        b.curve(p(52,33),p(71,7),p(28,13),p(50,39),RUST,2*z)
        b.curve(p(50,39),p(73,57),p(70,11),p(89,15),RUST,2*z)
        for i in range(4): line(85,16,91+i,12+i,RUST,.55)
    elif obj == 3:
        poly([(6,17),(74,8),(80,41),(12,50)],MUTED,1,MUTED,True)
        poly([(23,33),(86,26),(89,52),(27,59)],INK,.9,BUFF,True)
        b.t(*p(22,34), '17',z*16,'sans',PAPER)
        b.t(*p(45,50), '04',z*16,'sans',INK)
        circ(12,23,1.5,PAPER,.4,PAPER); circ(82,32,1.5,INK,.4,INK)
    elif obj == 4:
        poly([(3,15),(79,6),(82,16),(79,20),(84,23),(87,51),(10,60),(7,39),(11,34),(6,31)],RUST,1,BUFF,True)
        line(60,11,67,52,RUST,.6)
        for j in range(3): line(17,28+j*6,52-j*5,24+j*6,MUTED,.9)
        for j in range(4): line(68+j*2,17,72+j*2,42,RUST,.7)
    else:
        circ(42,32,25,INK,1.4,BUFF); circ(42,32,20,MUTED,.7)
        circ(36,31,3,INK,1,PAPER); circ(48,33,3,INK,1,PAPER)
        b.curve(p(37,30),p(49,7),p(63,61),p(85,48),RUST,.9*z)
        for j in range(5): line(20+j,47+j,24+j,50+j,MUTED,.55)

def cover(b):
    b.page(1)
    b.top('末班收件簿')
    b.t(28, 102, '退信签书', 51,'big')
    b.t(30, 134, '一只空信封，十八封诗信。', 14)
    # An unfolded envelope: torn corner, tracing of the old house, forwarding label.
    poly=[(36,249),(312,200),(376,376),(101,423)]
    b.poly(poly,INK,1.2,BUFF,True)
    b.poly([(36,249),(193,325),(312,200)],MUTED,.9)
    b.poly([(101,423),(171,322)],MUTED,.8)
    b.poly([(376,376),(222,303)],MUTED,.8)
    plan(b,99,291,.85)
    b.rect(245,249,68,42,PAPER,INK,.6)
    b.t(254,277,'17',23,'sans',MUTED)
    b.line(251,274,282,257,RUST,1.6)
    b.t(284,282,'04',20,'sans',RUST)
    for i in range(3):
        b.curve((19,381+i*5),(66,366+i*5),(91,396+i*5),(133,374+i*5),RUST,.8)
    b.circle(137,375,23,RUST,1.7)
    b.circle(137,375,19,RUST,.6)
    b.t(137,379,'退 件',10,'big',RUST,'center')
    b.curve((315,348),(357,295),(373,342),(358,352),RUST,1.3)
    b.curve((358,352),(329,370),(365,390),(390,345),RUST,1.3)
    b.t(28,484,'旧址  十七号',12,'sans',MUTED)
    b.t(28,508,'转交  堤上四号',16,'big')
    b.t(W-28,508,'翻至 02 页开信  ›',12,'sans',RUST,'right')
    b.link(280,474,110,45,2)
    b.folio('雁背里  ／  纸上投递')

def question_page(b):
    b.page(2); b.top('扉页')
    b.t(28,86,'今夜，你想问什么？',26,'big')
    b.t(28,116,'雁背里投递站停办前夜，末班收进一只摸不出信纸的信封。',10.8)
    b.t(28,134,'十七号搬到了堤上的四号，旧门早已拆走。',10.8)
    for n,(label,question) in enumerate(zip(QUESTIONS,MS['questions'])):
        y=152+n*34
        b.line(28,y,W-28,y)
        b.t(30,y+23,label,12,'sans',RUST)
        b.t(62,y+23,question,14,'body')
        b.link(28,y,W-56,33,3)
    b.line(28,254,W-28,254)
    b.t(28,280,'选一问，掷一次六面骰，翻 03 页。',15,'big')
    b.t(28,301,'没有骰子，将一至六分写在六张纸条上，折起混匀抽一张。',10.5)
    b.link(28,256,W-56,37,3)
    b.line(28,321,W-28,321,MUTED,.6,'[2 3] 0')
    b.t(28,348,'巡投存根',17,'big')
    b.t(W-28,347,'重读可另印《巡投信笺》。',10,'sans',MUTED,'right')
    for row, pair in enumerate((('问号','点数'),('街名','门牌'),('物件','戳字'),('首封页','回信页'))):
        y=385+row*43
        for x,label in zip((28,217),pair):
            b.t(x,y,label,11,'sans',MUTED)
            b.line(x+43,y+3,x+170,y+3,INK,.65)
    b.folio('任选一问  ／  一问只掷一次')

def streets(b):
    b.page(3); b.top('去程  ／  一')
    b.t(28,101,'街区索引',31,'big')
    b.t(28,140,'先找骰值所在的行，再找所选问题的列。',12)
    b.t(28,161,'抄下路名和门牌，带到 04 页。',12,'sans',RUST)
    centers=(127,232,337)
    b.t(34,208,'骰值',11,'sans',MUTED)
    for col,q in zip(centers,QUESTIONS):
        b.t(col,208,'问'+q,13,'big',INK,'center')
    for i in range(6):
        top=221+i*45
        b.line(28,top,W-28,top)
        b.t(45,top+29,str(i+1),18,'sans',RUST,'center')
        for col,q in zip(centers,QUESTIONS):
            obj,v=entry(q,i+1)
            b.t(col,top+26,f'{MS["pieces"][obj]["street"]} {GATES[v]:02d}',11.8,'body',INK,'center')
            b.link(col-45,top+1,90,43,4)
    b.line(28,491,W-28,491)
    b.t(28,521,'有了地址，翻 04 页查门牌。',12,'sans',RUST)
    b.link(28,495,W-56,37,4)
    b.folio('去程  ／  骰值 × 问号')

def gates(b):
    b.page(4); b.top('去程  ／  二')
    b.t(28,101,'门牌索引',31,'big')
    b.t(28,140,'沿街名横读，停在你记下的门牌。',12)
    b.t(28,161,'格内的数字就是第一封诗信的页码。',12,'sans',RUST)
    centers=[190,267,344]
    b.t(28,208,'街名',11,'sans',MUTED)
    for x,n in zip(centers,GATES): b.t(x,208,f'{n:02d} 号',12,'sans',INK,'center')
    for i,piece in enumerate(MS['pieces']):
        top=221+i*45
        b.line(28,top,W-28,top)
        b.t(29,top+28,piece['street'],15,'big')
        for v,x in enumerate(centers):
            dest=PAGE[(i,v)]
            b.t(x,top+28,f'{dest:02d} 页',14,'sans',RUST,'center')
            b.link(x-33,top+1,66,42,dest)
    b.line(28,491,W-28,491)
    b.t(28,521,'读完第一封，把信尾的两个戳字带去 23 页。',11.8,'sans')
    b.folio('去程  ／  街名 × 门牌')

def poem(b, page, obj, v):
    b.page(page); piece=MS['pieces'][obj]
    b.top(f'{piece["street"]}  ／  {GATES[v]:02d} 号')
    b.t(28,93,piece['mark'],14,'sans',RUST)
    b.t(28,137,TITLES[obj][v],27,'big')
    b.t(28,175,MS['voices'][VOICES[v]],12,'sans',MUTED)
    object_art(b,obj,297,75,.95)
    b.line(28,199,W-28,199)
    for i,s in enumerate(piece[VOICES[v]].splitlines()):
        b.t(30,247+31*i,s,14.4,'body')
    b.t(W-28,389,SIGNATURE[v],12,'sans',MUTED,'right')
    b.line(28,410,W-28,410,MUTED,.65,'[2 3] 0')
    b.t(28,437,'第一封',10,'sans',MUTED)
    b.t(88,437,'记下回邮戳',11,'sans')
    b.rect(158,416,58,30,None,RUST,1.1)
    b.rect(160,418,54,26,None,RUST,.35)
    b.t(187,437,STAMPS[obj][v],14,'big',RUST,'center')
    b.t(234,437,'到 23 页查回信。',12,'sans',RUST)
    b.link(84,412,298,38,23)
    b.t(28,472,'第二封',10,'sans',MUTED)
    following=PAGE[next_leaf((obj,v))]
    b.t(88,472,f'可补读第三人第 {following:02d} 页，',11.3,'sans',RUST)
    b.t(237,472,'或直达 24 页。',11.3,'sans',RUST)
    b.link(86,451,147,31,following)
    b.link(235,451,145,31,24)
    b.t(28,504,'第三封',10,'sans',MUTED)
    b.t(88,504,'翻到 24 页，领取末班回执。',11.3,'sans',RUST)
    b.link(87,483,286,31,24)
    b.t(28,532,'若又回到首封，核对存根的两个戳字，重查 23 页。',9.5,'sans',MUTED)
    b.link(28,514,W-56,25,23)
    b.folio('诗信  ／  '+OBJECT_NOTES[obj])

def stamps(b):
    b.page(23); b.top('回程  ／  戳字')
    b.t(28,101,'回邮戳索引',31,'big')
    b.t(28,141,'按首封的物件找一行，找到与信尾相同的两个戳字。',11.3)
    b.t(28,163,'戳字右边的页码，就是给你的回信。',12,'sans',RUST)
    b.t(28,209,'物件',11,'sans',MUTED)
    b.t(100,209,'信尾戳字  ／  回信页码',11,'sans',MUTED)
    for obj,piece in enumerate(MS['pieces']):
        top=222+obj*45
        b.line(28,top,W-28,top)
        b.t(29,top+28,piece['mark'],14,'big')
        # Within a shelf, physical left-to-right order is distinct from gate order.
        for v,x in zip((1,2,0),(100,200,300)):
            dest=PAGE[next_leaf((obj,v))]
            b.t(x,top+27,STAMPS[obj][v],12,'body')
            b.t(x+33,top+27,f'{dest:02d}',13,'sans',RUST)
            b.link(x-2,top+1,76,41,dest)
    b.line(28,492,W-28,492)
    b.t(28,512,'误投或页码与首封相同？按 02 页存根翻回首封，',11.2,'sans',RUST)
    b.t(28,532,'核对物件和两个戳字，重查本表。回信读「第二封」一行。',10.8,'sans')
    b.link(28,493,W-56,26,2)
    b.folio('回程  ／  同一物件的另一份证词')

def close(b):
    b.page(24); b.top('回程  ／  签收')
    b.t(28,100,'末班回执',32,'big')
    plan(b,37,147,1.22)
    for i in range(3):
        b.curve((166,199+i*6),(197,175+i*6),(245,223+i*6),(271,194+i*6),MUTED,.8)
    b.circle(298,189,29,RUST,1.5); b.circle(298,189,24,RUST,.6)
    b.t(298,194,'签 收',12,'big',RUST,'center')
    lines=['打烊以后，小曲退还最后一双剪刀。','阿绫把一张新信封摊平，梅姨按着旧封的针眼，','把那条路教给她。水缸稍往左，渡口移到反面。','桌上一直没有信纸。','那只信封就是她们约好寄来的东西。']
    assert ''.join(lines)==MS['closing']
    for i,s in enumerate(lines):
        b.t(28,264+i*29+(12 if i>=3 else 0),s,14.1,'big' if i==4 else 'body')
    b.line(28,442,W-28,442,MUTED,.7,'[2 3] 0')
    b.t(28,468,'谁把一个家，寄给了谁？',16,'body')
    b.line(28,503,W-28,503,MUTED,.65)
    b.t(28,530,'在此留一句回话，或写在巡投信笺上。想重走，回 02 页。',10.7,'sans',RUST)
    b.link(28,510,W-56,31,2)
    b.folio('此轮已签收  ／  雁背里投递站')

def route_slips(b,target):
    # One half-sheet master, placed twice at full scale on an A4 landscape sheet.
    with fitz.open() as master, fitz.open() as sheet:
        card=master.new_page(width=W,height=H)
        b.canvas(card,1,WHITE)
        b.t(28,35,'退信签书',11,'big',RUST)
        b.t(W-28,35,'雁背里投递站',10,'sans',MUTED,'right')
        b.line(28,45,W-28,45)
        b.t(28,82,'巡投信笺',26,'big')
        b.t(W-28,80,'每轮留一张',10,'sans',MUTED,'right')
        for i,(label,q) in enumerate(zip(QUESTIONS,MS['questions'])):
            y=111+18*i
            b.t(28,y,label,11,'sans',RUST)
            b.t(55,y,q,12)
        b.line(28,161,W-28,161)
        b.t(28,179,'选一问，掷一次骰。03 页查街名和门牌，04 页查首封。',10.3,'sans')
        b.t(28,196,'用首封的物件和戳字去 23 页找回信。若误回首封，核字再查。',10.3,'sans')
        b.t(28,213,'第二封可补读第三人，或到 24 页签收。',10.3,'sans')
        for i,pair in enumerate((('问号','点数'),('街名','门牌'),('物件','戳字'),('首封页','回信页'))):
            y=251+i*36
            for x,label in zip((28,217),pair):
                b.t(x,y,label,11,'sans',MUTED)
                b.line(x+43,y+3,x+170,y+3,INK,.65)
        b.line(28,381,W-28,381,MUTED,.55,'[2 3] 0')
        b.t(28,403,'首封里，我读到',12,'big')
        b.line(28,435,W-28,435,MUTED,.65)
        b.t(28,463,'回信里，另一人记得',12,'big')
        b.line(28,495,W-28,495,MUTED,.65)
        for x,label in zip((28,217),('补读页','签收日')):
            b.t(x,533,label,11,'sans',MUTED)
            b.line(x+43,536,x+170,536,INK,.65)
        b.t(28,565,'沿纸中线裁开。读完一轮留底，下次换一张。',10,'sans',MUTED)
        b.t(W-28,565,'存  根',10,'big',RUST,'right')
        width=297/25.4*72
        full=sheet.new_page(width=width,height=H)
        for side in range(2):
            x=side*width/2+(width/2-W)/2
            full.show_pdf_page(fitz.Rect(x,0,x+W,H),master,0)
        full.draw_line((width/2,12),(width/2,H-12),color=RULE,width=.55,dashes='[3 4] 0')
        sheet.set_metadata(dict(title='退信签书 · 巡投信笺',subject='一张 A4 两轮纸上巡投'))
        sheet.set_language('zh-CN')
        target.parent.mkdir(parents=True,exist_ok=True)
        sheet.save(target,garbage=4,deflate=True)

def build(output,font_dir,cards=None):
    validate(all_routes())
    with tempfile.TemporaryDirectory(prefix='postmark-fonts-') as tmp:
        b=Book(tmp,font_dir)
        cover(b); question_page(b); streets(b); gates(b)
        for i,(obj,v) in enumerate(LEAVES,5): poem(b,i,obj,v)
        stamps(b); close(b)
        cards = cards or output.with_name(output.stem+'-route-slips.pdf')
        if output.resolve() == cards.resolve():
            raise SystemExit('信笺与签书须使用不同的输出路径。')
        route_slips(b,cards)
        b.save(output)
    print(f'{output.name}: 24 pages, 18 letters. {cards.name}: 2 route slips on one A4 sheet.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'edition/postmark-lots.pdf')
    parser.add_argument('--font-dir',type=Path,default=Path('/usr/share/fonts/opentype/noto'))
    parser.add_argument('--cards',type=Path,help='Output path for the standalone two-up reader slips.')
    args=parser.parse_args()
    build(args.output,args.font_dir,args.cards)
