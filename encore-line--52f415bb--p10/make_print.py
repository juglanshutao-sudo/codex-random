"""Typeset the original A4 paper edition with PyMuPDF. Coordinates in points."""
from pathlib import Path
from io import BytesIO
import os
from fontTools import subset
from fontTools.ttLib import TTFont
import fitz
from roster import BILLS, CAST, VOICE
from verify import analyze

ROOT=Path(__file__).parent
INK=(.10,.15,.16)
DARK=(.03,.30,.32)
RUST=(.64,.19,.12)
GRAY=(.34,.37,.36)
PALE=(.94,.96,.94)
LINE=(.74,.78,.76)
W,H=595.28,841.89
# Keep each font's licence information in the subset embedded in the artifact.
def print_fonts():
    liberation = Path(os.getenv('ENCORE_LATIN_FONTS', '/usr/share/fonts/truetype/liberation'))
    cjk = Path(os.getenv('ENCORE_CJK_FONT', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'))
    repertoire = Path(__file__).read_text(encoding='utf-8') + (ROOT/'roster.py').read_text(encoding='utf-8')
    def embedded(path, index=-1):
        font = TTFont(path, fontNumber=index)
        options = subset.Options()
        options.name_IDs = ['*']
        options.retain_gids = True
        options.drop_tables.append('FFTM')
        sub = subset.Subsetter(options=options)
        sub.populate(text=repertoire)
        sub.subset(font)
        buffer = BytesIO()
        font.save(buffer)
        return fitz.Font(fontbuffer=buffer.getvalue())
    latin = {'serif':'LiberationSerif-Regular','sans':'LiberationSans-Bold','mono':'LiberationMono-Regular'}
    return {**{key:embedded(liberation/(name+'.ttf')) for key,name in latin.items()},
            'zh':embedded(cjk, 2)}


FONTS=print_fonts()
DOC=fitz.open()

def txt(page,x,y,s,size=12,font='zh',color=INK):
    assert x+FONTS[font].text_length(s,fontsize=size) <= W-18, (s,x)
    page.insert_text((x,y),s,fontsize=size,fontname='F'+font,color=color)

def line(page,x1,y1,x2,y2,color=LINE,width=.6,dashes=None):
    page.draw_line((x1,y1),(x2,y2),color=color,width=width,dashes=dashes)

def box(page,x,y,w,h,fill=None,stroke=LINE):
    page.draw_rect((x,y,x+w,y+h),color=stroke,fill=fill,width=.65)

def page(heading,slug,num):
    p=DOC.new_page(width=W,height=H)
    for key,font in FONTS.items():
        p.insert_font(fontname='F'+key,fontbuffer=font.buffer)
    txt(p,38,46,'ENCORE LINE',14,'sans',DARK)
    txt(p,414,45,slug,10,'mono',GRAY)
    line(p,38,59,557,59,DARK)
    txt(p,38,105,heading,28)
    line(p,38,795,557,795,DARK)
    txt(p,38,815,'邻声终曲   /   单人纸牌节目册',9,color=GRAY)
    txt(p,495,815,f'{num:02}  /  06',9,'mono',GRAY)
    return p

def lines(p,x,y,items,size=12,leading=21):
    for i,s in enumerate(items):
        txt(p,x,y+i*leading,s,size)

def label(p,x,y,s):
    txt(p,x,y,s,13,color=DARK)

def emblem(p,x,y,code,sz=14):
    # Distinct engraved glyphs remain recognizable on monochrome printers.
    r=sz/2
    if code=='B':
        p.draw_circle((x,y),r,color=DARK,width=1.7)
        line(p,x-r*.65,y+r*.35,x+r*.65,y+r*.35,DARK,1)
    elif code=='D':
        box(p,x-r,y-r,sz,sz,stroke=RUST)
        line(p,x-r+1,y-r+1,x+r-1,y+r-1,RUST,1.4)
    else:
        pts=[(x,y-r),(x+r,y+r),(x-r,y+r),(x,y-r)]
        p.draw_polyline(pts,color=INK,width=1.4)
        line(p,x,y-r+2,x,y+r-2,INK,.8)

def cover():
    p=page('邻声终曲','PLAYER BOOK',1)
    txt(p,38,143,'A concert in your hands',26,'serif',RUST)
    lines(p,38,176,['一排乐手，一场接奏。你选出相邻的两位，一位留下，另一位谢幕。',
                       '照节目单的约定，让指定乐手奏出最后一个音。'])
    label(p,38,240,'准备')
    lines(p,38,263,['把第 2 页单面打印并沿细框裁开。准备八枚小硬币或豆子，一支笔。',
                     '从第 3 页选一场，按所列顺序从左至右排牌，全部使用开场音色。'])
    label(p,38,334,'每拍选一对相邻乐手')
    lines(p,38,357,['比较两人当前音色。铃胜鼓，鼓胜簧，簧胜铃。音色相同，左方留下。',
                     '落败者离场，其余牌靠拢。胜者第一次留下时，用豆子盖住开场音色。',
                     '此后该乐手始终使用返场音色。每拍只结算一次。'])
    box(p,38,429,519,94,PALE)
    txt(p,50,451,'一拍示范',12,color=DARK)
    txt(p,50,475,'A 铃    B 簧    C 鼓    D 铃    E 簧',14)
    txt(p,50,500,'选 B、C。鼓胜簧，B 离场。C 首胜改用铃。新队列为 A、C、D、E。',11)
    label(p,38,562,'如何谢幕')
    lines(p,38,587,['最后留场者要与节目单一致。首演场还要求指定二人直接交手过一次，',
                     '当场勾选即可。目标全部达成就赢；否则清空标记，重排队列再来。'])
    label(p,38,663,'独立游戏与自由加演')
    lines(p,38,688,['第 4 页可复印作逐拍记录。第 5 页为提示，第 6 页为解答，可另放。',
                     '自拟节目时，洗牌随意演完一局，记下独奏者和其中一场直接合奏。',
                     '恢复原始队列，邀请自己再次达成这两项要求。'])

def deck():
    p=page('乐手牌','CUT SHEET',2)
    txt(p,38,131,'沿八个细框裁下，所有图文均在正面。盖住开场一栏，表示已转入返场。',11)
    for i,(key,actor) in enumerate(CAST.items()):
        x=38+(i%2)*263
        y=152+(i//2)*139
        box(p,x,y,254,130)
        txt(p,x+12,y+48,key,43,'serif',DARK)
        txt(p,x+56,y+40,actor.name,21)
        line(p,x+12,y+59,x+242,y+59)
        txt(p,x+15,y+82,'开场',11,color=GRAY)
        txt(p,x+134,y+82,'返场',11,color=GRAY)
        line(p,x+123,y+73,x+123,y+115)
        for dx,code in [(18,actor.opening),(137,actor.encore)]:
            emblem(p,x+dx+4,y+105,code,17)
            txt(p,x+dx+21,y+110,VOICE[code],15)
    box(p,38,716,517,56,PALE)
    txt(p,50,740,'桌边参考条',13,color=DARK)
    txt(p,50,759,'铃胜鼓     鼓胜簧     簧胜铃     ｜     同声左胜     ｜     首胜换声',12)

def bills():
    p=page('本季节目单','PLAYBILLS',3)
    txt(p,38,133,'每场都从零枚返场标记开始。成功后可在节目编号前的方框打勾。',11)
    for i,(bid,b) in enumerate(BILLS.items()):
        y=160+76*i
        line(p,38,y,557,y)
        box(p,39,y+15,10,10)
        txt(p,57,y+30,bid,20,'serif',RUST)
        txt(p,93,y+28,b.title,17)
        txt(p,350,y+26,'排练  /  五人' if not b.duet else '首演  /  八人',11,color=GRAY)
        txt(p,93,y+53,' '.join(b.order),15,'mono',DARK)
        txt(p,350,y+53,'终曲 '+b.solo+'     '+('搭档 '+b.duet if b.duet else '自由合奏'),12)
        if b.duet:
            box(p,501,y+42,10,10)
    txt(p,38,783,'节目标明的搭档须亲自相遇。两人曾分别击败同一乐手，不算完成。',10,color=GRAY)

def log_sheet():
    p=page('逐拍排演记录','REPLAY SHEET',4)
    txt(p,38,133,'每次演出用一张，和第 3 页节目单一起取用。五人填四拍，八人填七拍。',11)
    for x,y,title,end in [(38,174,'场次',184),(211,174,'第几次尝试',345),(371,174,'日期',556),
                          (38,215,'起始队列',314),(338,215,'指定独奏',426),(445,215,'搭档',556)]:
        txt(p,x,y,title,12,color=DARK)
        line(p,x+FONTS['zh'].text_length(title,fontsize=12)+8,y+3,end,y+3,GRAY)
    txt(p,38,263,'按左至右抄下当拍的两位编号。留下者以后用其返场音色。',11)
    txt(p,38,284,'只有节目单指定的两人直接同台时，才勾最右栏。',11)
    edges=[38,77,150,213,303,472,557]
    headers=['拍','所选邻对','留下者','返场音色','合拢后的队列','指定同台']
    y_top=306
    box(p,edges[0],y_top,519,35,PALE)
    for x,title in zip(edges,headers):
        txt(p,x+8,y_top+23,title,11,color=DARK)
    for index in range(7):
        top=341+index*43
        line(p,38,top,557,top)
        txt(p,49,top+26,str(index+1),15,'serif')
        box(p,505,top+15,13,13,stroke=GRAY)
    for x in edges:
        line(p,x,y_top+35,x,642,GRAY,.55)
    line(p,38,642,557,642,GRAY)
    label(p,38,681,'谢幕核对')
    txt(p,38,711,'实际独奏',12)
    line(p,95,715,154,715,GRAY)
    for x,title in [(183,'搭档已同台'),(300,'本场无指定搭档'),(447,'节目单达成')]:
        box(p,x,700,12,12,stroke=GRAY)
        txt(p,x+19,711,title,11)
    txt(p,38,755,'复演：按起始队列摆牌，逐拍照“所选邻对”重走，再与记录的队列对照。',11)

def hints(reports):
    p=page('导演提词','HINTS',5)
    txt(p,38,134,'先遮住右栏。需要第一拍时再揭左栏，仍卡住时看右栏。',11)
    txt(p,98,175,'提示一 · 一种可行的开场',13,color=DARK)
    txt(p,326,175,'提示二 · 承接左栏的第二拍',13,color=DARK)
    for i,(bid,b) in enumerate(BILLS.items()):
        y=192+i*68
        line(p,38,y,557,y)
        txt(p,38,y+34,bid,23,'serif',RUST)
        v=reports[bid]['example']
        txt(p,98,y+32,'先邀请 '+v[0][0]+' 和 '+v[0][1],14)
        txt(p,326,y+32,'接着选 '+v[1][0]+' 和 '+v[1][1],14)
    txt(p,38,771,'走了其他开场仍有机会。可重排再用提示，或让终端按当前进度给提示。',10,color=GRAY)

def answers(reports):
    p=page('谢幕记录','SOLUTIONS',6)
    txt(p,38,134,'每组字母表示从左至右相邻的两人。依次回放，每拍都应只剩一位领奏。',11)
    for i,(bid,b) in enumerate(BILLS.items()):
        y=151+i*76
        r=reports[bid]
        line(p,38,y,557,y)
        txt(p,38,y+37,bid,23,'serif',RUST)
        txt(p,90,y+27,b.title,15)
        txt(p,90,y+52,'   '.join(r['example']),14,'mono',DARK)
        txt(p,361,y+26,f"成功演出树  {r['winning_trees']} / {r['trees']}",10,color=GRAY)
    txt(p,38,779,'两处互不影响的合奏若调换时序，仍算同一棵演出树。每行只列一组解。',10,color=GRAY)

if __name__=='__main__':
    reports={key:analyze(b) for key,b in BILLS.items()}
    cover(); deck(); bills(); log_sheet(); hints(reports); answers(reports)
    DOC.set_metadata({'title':'邻声终曲 · Encore Line','author':'Encore Line','subject':'单人纸牌 · 可打印节目册'})
    DOC.save(ROOT/'print'/'encore-line.pdf',garbage=4,deflate=True,no_new_id=True)
