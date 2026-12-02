"""Build the A4 paper edition with embedded, subset Chinese fonts. See README."""
import json
from pathlib import Path
import tempfile

import fitz
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.ttLib import TTFont

from wick import BASE, SHOPS, replay, total

OUT = BASE / 'print'
PROOF = BASE / 'evidence'
W, H = 595.28, 841.89
INK = (.12, .14, .13)
MUTED = (.27, .30, .28)
RULE = (.60, .60, .54)
PALE = (.947, .937, .88)
RED = (.54, .19, .115)
BLUE = (.09, .29, .44)
WHITE = (1, 1, 1)
LEFT, RIGHT = 37, W-37


class Press:
    def __init__(self, fonts):
        self.fonts = fonts
        self.doc = fitz.open()

    def page(self):
        self.p = self.doc.new_page(width=W, height=H)
        for name, data in self.fonts.items():
            self.p.insert_font(fontname=name, fontbuffer=data)

    def t(self, x, y, words, size=11, font='body', color=INK, align='left'):
        words = str(words)
        if font in self.fonts:
            width = FONT_WIDTHS[font].text_length(words, fontsize=size)
        else:
            width = fitz.get_text_length(words, fontname=font, fontsize=size)
        x -= width * {'center': .5, 'right': 1, 'left': 0}[align]
        self.p.insert_text((x,y),words,fontsize=size,fontname=font,color=color)

    def line(self,x,y,x2,y2,width=.7,color=RULE):
        self.p.draw_line((x,y),(x2,y2),width=width,color=color)

    def box(self,x,y,w,h,fill=None,stroke=RULE,width=.6):
        self.p.draw_rect((x,y,x+w,y+h),color=stroke,fill=fill,width=width)

    def poly(self,pts,fill=None,color=INK,width=.9,close=False):
        self.p.draw_polyline(pts,color=color,fill=fill,width=width,closePath=close)

    def save(self, path):
        self.doc.set_metadata({'title':'灯芯账 · Candle Invoice', 'author':'Candle Invoice'})
        self.doc.save(path,deflate=True,garbage=4,no_new_id=True)
        self.doc.close()


def emblem(p,x,y,motif):
    """Three A4-scale line blocks: a ferry lamp, footlights, and a scribe's taper."""
    def line(pts,w=.9,c=INK):
        p.poly([(x+a,y+b) for a,b in pts],color=c,width=w)
    def candle(cx,top,bottom,wide=8):
        line([(cx-wide,top+1),(cx-wide,bottom),(cx+wide,bottom),(cx+wide,top),
              (cx+3,top+2),(cx,top),(cx-4,top+2),(cx-wide,top+1)],1.2)
        line([(cx-3,top+2),(cx-3,top+10),(cx-1,top+11),(cx,top+5)])
        line([(cx,top),(cx,top-4)])
        p.poly([(x+cx,y+top-4),(x+cx-3,y+top-8),(x+cx-1,y+top-13),
                (x+cx+1,y+top-18),(x+cx+3,y+top-10)],fill=RED,color=RED,width=.5,close=True)
        for dx in range(-wide+3,wide,4):
            line([(cx+dx,bottom-3),(cx+dx,top+15)],.35)
    if motif=='water':
        line([(5,61),(46,61),(53,53),(0,53),(5,61)],1.2)
        line([(11,53),(9,21),(37,21),(35,53)],1.2)
        line([(6,21),(24,12),(41,21),(6,21)],1.1)
        line([(18,14),(19,8),(22,5),(27,6),(30,13)],.9)
        candle(23,41,51,6)
        for yy,dx in [(66,3),(70,-1),(74,6)]:
            line([(dx,yy),(dx+9,yy-1),(dx+15,yy+1),(dx+25,yy-1),(dx+35,yy),(dx+43,yy-1)],.6)
    elif motif=='stage':
        for cx,top in [(9,44),(27,32),(45,40)]:
            candle(cx,top,62,6)
        line([(0,64),(54,64),(51,70),(3,70),(0,64)],1.2)
        for xx in range(4,51,5):line([(xx,65),(xx+2,68)],.45)
    else:
        line([(0,63),(12,59),(27,63),(42,59),(54,62),(54,69),(40,66),(27,71),(12,66),(0,70),(0,63)],1)
        for off in (1.5,3.3):line([(1,63+off),(12,60+off),(27,64+off),(42,60+off),(53,62+off)],.45)
        candle(26,31,60,7)
        line([(15,60),(37,60),(39,62),(14,62),(15,60)])


def heading(p, folio, label, title, subtitle, motif):
    p.t(LEFT,37,'C A N D L E    I N V O I C E',9,'hebo',RED)
    p.line(LEFT,46,RIGHT,46,1.3,INK)
    p.t(LEFT,87,title,33,'serif')
    p.t(LEFT,109,subtitle,10.2,'body',MUTED)
    p.t(RIGHT,37,label+'   /   '+folio,9,'body',MUTED,'right')
    emblem(p,RIGHT-57,51,motif)


def section(p,y,title,english):
    p.line(LEFT,y-17,RIGHT,y-17,1.3,INK)
    p.t(LEFT,y+2,title,15,'serif')
    p.t(RIGHT,y,english,10,'tiit',MUTED,'right')


def foot(p,folio):
    p.line(LEFT,798,RIGHT,798,.7,INK)
    p.t(LEFT,815,'灯芯账   /   蜡铺六夜',9,'body',MUTED)
    p.t(RIGHT,815,'CANDLE INVOICE     /     '+folio,8.5,'helv',MUTED,'right')


def sheet(p, shop, trace=None, dice=None):
    p.page()
    heading(p,shop['folio'],'六夜店账',shop['title'],shop['line'],shop['motif'])
    p.box(LEFT,135,RIGHT-LEFT,34,PALE,None)
    p.t(LEFT+10,156,f'开店　燃线 0　／　库存 {shop["stock"]} 蜡',12,'serif')
    p.t(RIGHT-10,156,f'续租线　净收 ≥ {shop["target"]} 枚',12,'serif',INK,'right')
    section(p,207,'订货簿','Book of commissions')
    xs = [LEFT+1,LEFT+46,LEFT+124,LEFT+192,LEFT+255,LEFT+295,LEFT+350]
    headings = ['凭单','订户','燃线窗口','用蜡','收款','签收']
    for x,h in zip(xs,headings):p.t(x,234,h,10,'body',MUTED)
    # The drawn bar is redundant with the inclusive printed range, and remains legible in grayscale.
    axis_left,axis_right=xs[-1], RIGHT-7
    def scale(n):return axis_left+(axis_right-axis_left)*n/30
    for n in (0,10,20,30):
        p.t(scale(n),234,str(n),8,'helv',MUTED,'center')
        p.line(scale(n),241,scale(n),401,.32)
    p.line(LEFT,242,RIGHT,242,.7,INK)
    delivered = {m.order:i for i,m in enumerate(trace or [],1) if m.order!='-'}
    for i,(code,name,lo,hi,cost,price) in enumerate(shop['orders']):
        baseline=263+27*i
        p.t(xs[0]+5,baseline,code,14,'tibo',RED)
        p.t(xs[1],baseline,name,11.5,'serif')
        p.t(xs[2],baseline,f'{lo}–{hi}',12,'body')
        p.t(xs[3]+5,baseline,str(cost),12,'body')
        p.t(xs[4]+5,baseline,str(price),12,'body')
        p.box(xs[5]+2,baseline-11,12,12)
        if code in delivered:p.t(xs[5]+8,baseline-1,delivered[code],10,'hebo',BLUE,'center')
        y=baseline-4
        p.line(scale(lo),y,scale(hi),y,2.5,RED)
        for n in (lo,hi):p.line(scale(n),y-3,scale(n),y+3,.8,RED)
        p.line(LEFT,baseline+8,RIGHT,baseline+8,.42)
    section(p,445,'逐夜过账','Six nights at the counter')
    p.t(LEFT,467,'圈一骰推进燃线，余骰入库。交单后才熔损，结存带入次夜。',10.8)
    bounds = [LEFT,70,139,187,235,295,340,388,440,494,RIGHT]
    labels=['夜','原骰¹','燃骰','燃线','入库后','单号','耗蜡','损额²','实熔','结存']
    p.box(LEFT,480,RIGHT-LEFT,24,PALE,None)
    for i,label in enumerate(labels):
        p.t((bounds[i]+bounds[i+1])/2,496,label,9.5,'body',INK,'center')
    for i in range(7):
        p.line(LEFT,504+i*26,RIGHT,504+i*26,.55,INK if i in (0,6) else RULE)
    for x in bounds[1:-1]:p.line(x,504,x,660,.43)
    for i in range(6):
        y=521+i*26
        vals=[i+1,'','', '', '', '', '',shop['loss'][i],'','']
        if trace:
            m=trace[i]
            vals=[i+1,'',m.step,m.state.wick,m.before,m.order,
                  m.spent,shop['loss'][i],m.melted,m.state.wax]
        for j,v in enumerate(vals):
            p.t((bounds[j]+bounds[j+1])/2,y,v,11,'body',MUTED if j in (0,7) else BLUE,'center')
        if trace:
            for k,die in enumerate(dice[i]):
                center=(bounds[1]+bounds[2])/2 + (-12 if k==0 else 12)
                p.t(center,y,die,11,'body',BLUE,'center')
                if k==dice[i].index(m.step):
                    p.p.draw_circle((center,y-4),8.4,color=BLUE,width=.85)
    p.t(LEFT,679,'¹ 记两枚点数。　² 损额已印好，实熔取损额与交单后余蜡的较小值。',9.7,'body',MUTED)
    section(p,721,'六夜清账','Close of business')
    for x,text in [(LEFT,'收款合计'),(224,'违单数 × 2'),(409,'净收')]:p.t(x,747,text,11,'body')
    for x,w in [(100,70),(304,59),(451,105)]:p.line(x,751,x+w,751,.9,INK)
    p.t(191,747,'−',14,'body')
    p.t(382,747,'=',14,'body')
    if trace:
        a,b,c=total(shop,trace[-1].state)
        for x,v in [(131,a),(332,b),(505,c)]:p.t(x,746,v,14,'tibo',BLUE,'center')
    p.t(LEFT,774,'每张未交凭单扣 2 枚，包括尚未进入窗口的订单。剩蜡无残值。',10,'body',MUTED)
    foot(p,shop['folio'])


def rules(p):
    p.page()
    heading(p,'R1','玩法','灯芯账','一人，一张店账，两枚普通六面骰，一支铅笔。','water')
    section(p,167,'先开哪一间铺？','Choose a counter')
    p.t(LEFT,194,'第一次选渡口。把该店账单面印在 A4 纸上，按页首记初始库存。',11.5)
    p.t(LEFT,214,'全局只有六夜。六张订单与各夜损额从一开始就公开。',11.5)
    p.t(LEFT,234,'实骰每夜再掷。复演固定骰串时，先遮住后面的点数，逐夜揭开。',11.5)
    section(p,284,'每一夜','From roll to closing stock')
    steps = [
        ('01','掷两骰，分工','把两枚点数抄在原骰栏，圈选一枚作燃骰。若两骰同点，只有一种分工。'),
        ('02','点到才开单','新燃线 = 旧燃线 + 燃骰。入库后 = 上夜结存 + 另一骰。首夜使用初蜡。'),
        ('03','选一张，或等','新燃线落在窗口内（含两端）、入库后蜡量够用、凭单尚未签收，才可交。'),
        ('04','熔损，关柜','交付时扣掉用蜡，在签收框写夜号；等单则写「–」，耗蜡为零。'),
    ]
    for i,(n,title,line) in enumerate(steps):
        y=321+i*57
        p.t(LEFT,y,n,18,'tiit',RED)
        p.t(LEFT+40,y,title,15,'serif')
        p.t(LEFT+40,y+20,line,10.7)
    p.t(LEFT+40,532,'实熔 = 损额与剩蜡中的较小值。结存 = 入库后 − 耗蜡 − 实熔。',10.7)
    p.t(LEFT+40,551,'即使跳过一个窗口，也不能沿途交付。一夜最多一单，整局每单一次。',10.7)
    section(p,603,'第六夜后','Settle the lease')
    p.t(LEFT,632,'加总已交订单的收款；每张未交单扣 2，得净收。净收达到页首续租线即赢。',11.4)
    p.t(LEFT,652,'未开的窗口也要付违单费。剩蜡不兑钱，负分照记。',11.4)
    p.box(LEFT,695,RIGHT-LEFT,74,PALE,None)
    p.t(LEFT+13,718,'练一手　／　渡口开门，掷出 5、6。',13,'serif')
    p.t(LEFT+13,740,'选 5 作燃骰：燃线到 5，库存 2 + 6 = 8。交 A 用 4，熔 1，结存 3。',11)
    p.t(LEFT+13,758,'也可改交 B 或等单。若改选 6，燃线会越过 A 的最后一格。',11)
    foot(p,'R1')
    p.page()
    heading(p,'R2','说明谱','今晚先别交','抄经蜡铺的一次实玩。用一张纸盖住尚未读到的行，即可逐夜跟局。','page')
    section(p,167,'抄经铺的六次选择','An annotated account')
    notes=[
        ('3 / 1','燃 1，等','让 3 入蜡库，暂缓晨课短烛。首夜无损，留下 4 蜡给双芯。'),
        ('5 / 4','燃 4，交 B','燃线到 5，带上 9 蜡。花 7 交双芯，余 2 恰被今夜熔尽。'),
        ('5 / 2','燃 2，等','两种走法都交不了单。慢行让 5 入库，准备朱砂台灯。'),
        ('4 / 3','燃 3，交 C','抵达 10，入库后有 9。用 4，熔 2，留 3。'),
        ('5 / 1','燃 1，等','快走可立即交 D。这里让 5 入库，把 8 蜡押给昂贵的细描。'),
        ('4 / 4','燃 4，交 E','抵达 15，有 12 蜡；付 8，熔 2，余 2。双骰同点只算一种分工。')
    ]
    for i,(pair,action,note) in enumerate(notes):
        y=205+56*i
        p.t(LEFT,y,f'{i+1:02d}',16,'tiit',RED)
        p.t(LEFT+43,y,pair,12,'body')
        p.t(LEFT+129,y,action,14,'serif')
        p.t(LEFT+43,y+19,note,11)
        p.line(LEFT,y+29,RIGHT,y+29,.5)
    p.box(LEFT,542,RIGHT-LEFT,56,PALE,None)
    p.t(LEFT+12,566,'收款 10 + 6 + 12 = 28　　违单 A、D、F 共扣 6',12,'serif')
    p.t(LEFT+12,585,'净收 22，达到续租线 15。第五夜若改交 D，最后一掷仍不知道会是什么。',10.8)
    section(p,646,'换铺复演','Three fixed rolls')
    p.t(LEFT,672,'用下列骰串挑战同一家铺；熟悉骰串后可公开全谱，尝试重排六夜。',11)
    for i,(key,name) in enumerate([('ferry','渡口'),('theatre','后台'),('archive','抄经')]):
        record=json.loads((BASE/'examples'/f'{key}-play.json').read_text())
        y=701+i*26
        p.t(LEFT,y,name,12,'serif')
        for j,pair in enumerate(record['dice']):
            p.t(LEFT+102+j*71,y,f'{pair[0]} / {pair[1]}',11,'body',INK,'center')
    foot(p,'R2')


def odds_lesson(p):
    from endgame import forecast, revealed
    record=json.loads((BASE/'examples/loft-return.json').read_text())
    shop,state,night,pair=revealed(record,5)
    choices=forecast(shop,state,night,pair)
    deal=next(m for m,_ in choices if (m.step,m.order)==(1,'C'))
    hold=next(m for m,_ in choices if (m.step,m.order)==(1,'-'))
    p.page()
    heading(p,'R3','终局练习','刚好够续租','后台蜡铺，第五夜。拿 1 作燃骰，今晚该交换景手烛，还是等？','stage')
    p.box(LEFT,135,RIGHT-LEFT,39,PALE,None)
    p.t(LEFT+12,160,'当前账面　已交 A、B　 ／　燃线 8　 ／　结存 5　 ／　今夜掷出 4、1',12,'serif')
    section(p,214,'押一笔小单','Take the five-coin commission')
    p.t(LEFT,244,'选 1 烧，燃线到 9，余骰 4 入库，共 9 蜡。交 C 用 3，今夜熔 2，带 4 蜡过夜。',11)
    p.t(LEFT,265,'最后一夜还能交 D 吗？纵横各取一枚点数，格中是该掷按最佳选择结账的净收。',11)
    x,y,size=LEFT+27,317,34
    p.t(x,297,'甲骰 ↓　乙骰 →',10.5,'body',MUTED)
    for j in range(6):
        p.t(x+(j+.5)*size,y-8,j+1,11,'hebo',MUTED,'center')
        p.t(x-14,y+(j+.62)*size,j+1,11,'hebo',MUTED,'center')
    scores=[]
    guaranteed=[]
    for a in range(1,7):
        for b in range(1,7):
            value=max(out.coins for _,out in forecast(shop,deal.state,5,(a,b)))
            guaranteed.append(max(out.coins for _,out in forecast(shop,hold.state,5,(a,b))))
            scores.append(value)
            left,top=x+(b-1)*size,y+(a-1)*size
            p.box(left,top,size,size,PALE if value>=shop['target'] else None)
            p.t(left+size/2,top+23,value,15,'tibo',INK,'center')
    assert sorted(set(scores))==[9,22] and scores.count(22)==27 and set(guaranteed)=={15}
    tx=LEFT+279
    p.t(tx,337,'末夜要补至少 4 蜡',15,'serif')
    p.t(tx,365,'只要一骰 ≥ 4，就让它入库。',11)
    p.t(tx,386,'另一骰烧 1–6，都会落在 D 的窗口。',10.7)
    p.t(tx,426,'两骰皆 ≤ 3 的九格',15,'serif')
    p.t(tx,454,'交不起 D，最后只能收 9 枚。',11)
    p.t(tx,475,'其余 27 格收 22 枚，超过续租线。',10.7)
    p.t(tx,512,'平均净收　18.75 枚',13,'serif',RED)
    section(p,571,'把单留在柜上','Wait one night')
    p.t(LEFT,600,'改为不交 C：9 蜡扣损额 2，结存 7。末夜任一骰入库，都凑得够 D 的 8 蜡。',11)
    p.t(LEFT,621,'另一骰让燃线落在 10–15，仍在窗口。只交 D，三单收款 3 + 7 + 11，扣 6。',11)
    p.box(LEFT,650,RIGHT-LEFT,75,PALE,None)
    p.t(LEFT+14,676,'求最高平均收入　→　交 C',15,'serif')
    p.t(LEFT+14,705,'求稳续租　→　等一夜',15,'serif')
    p.t(RIGHT-14,676,'27 / 36 种掷法续租',11,'body',INK,'right')
    p.t(RIGHT-14,705,'36 / 36 种掷法恰收 15',11,'body',INK,'right')
    p.t(LEFT,753,'两枚公平骰独立掷出，36 个格等可能。交换甲乙算两种结果；对角格各算一次。',10)
    foot(p,'R3')


FONT_WIDTHS={}
def make_fonts(tmp):
    source=Path(__file__).read_text()+json.dumps(SHOPS,ensure_ascii=False)
    keep=set(ord(c) for c in source) | set(range(32,127)) | {0x2212,0x2265}
    files={}
    for name,file in [('body','NotoSansCJK-Regular.ttc'),('serif','NotoSerifCJK-Bold.ttc')]:
        original=Path('/usr/share/fonts/opentype/noto')/file
        font=TTFont(original,fontNumber=2)  # Simplified Chinese, index 2 of Noto CJK OTC
        # Convert only needed CFF outlines to a TrueType subset; this preserves
        # Unicode glyph mapping across PDF viewers that differ on CID-keyed CFF.
        cmap={code:g for code,g in font.getBestCmap().items() if code in keep}
        glyphs=font.getGlyphSet()
        names=['.notdef',*sorted(set(cmap.values())-{'.notdef'})]
        builder=FontBuilder(font['head'].unitsPerEm,isTTF=True)
        builder.setupGlyphOrder(names)
        builder.setupCharacterMap(cmap)
        outlines={}
        for glyph in names:
            pen=TTGlyphPen(None)
            glyphs[glyph].draw(Cu2QuPen(pen,max_err=1.0,reverse_direction=True))
            outlines[glyph]=pen.glyph()
        builder.setupGlyf(outlines)
        builder.setupHorizontalMetrics({g:font['hmtx'][g] for g in names})
        builder.setupHorizontalHeader(ascent=font['hhea'].ascent,descent=font['hhea'].descent)
        builder.setupNameTable({'familyName':'Invoice '+name,'styleName':'Regular',
                                'psName':'Invoice-'+name,'fullName':'Invoice '+name,
                                'copyright':font['name'].getDebugName(0),
                                'licenseDescription':font['name'].getDebugName(13),
                                'licenseInfoURL':font['name'].getDebugName(14)})
        builder.setupOS2()
        builder.setupPost()
        path=Path(tmp)/(name+'.ttf')
        builder.font.recalcTimestamp=False
        builder.font['head'].created=builder.font['head'].modified=3600000000
        builder.save(path)
        data=path.read_bytes()
        files[name]=data
        FONT_WIDTHS[name]=fitz.Font(fontbuffer=data)
    return files


def previews(path,names):
    with fitz.open(path) as doc:
        for page,name in zip(doc,names):
            page.get_pixmap(matrix=fitz.Matrix(1.65,1.65),alpha=False).save(PROOF/name)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        fonts=make_fonts(tmp)
        pages=Press(fonts)
        for shop in SHOPS.values():sheet(pages,shop)
        pages.save(OUT/'shop-ledgers.pdf')
        manual=Press(fonts)
        rules(manual)
        odds_lesson(manual)
        manual.save(OUT/'rulebook.pdf')
        filled=Press(fonts)
        for key in SHOPS:
            record=json.loads((BASE/'examples'/f'{key}-play.json').read_text())
            sheet(filled,*replay(record),record['dice'])
        filled.save(OUT/'closed-ledgers.pdf')
    previews(OUT/'shop-ledgers.pdf',[f'ledger-{key}.png' for key in SHOPS])
    previews(OUT/'rulebook.pdf',['rules.png','worked-example.png','odds-lesson.png'])
    previews(OUT/'closed-ledgers.pdf',['closed-ferry.png','closed-theatre.png','closed-archive.png'])
