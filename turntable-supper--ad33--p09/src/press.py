"""Draw the printable game with vector geometry and embedded Chinese text.
Run with system Python, Pycairo and Noto CJK fonts.
"""
import math
import sys
from pathlib import Path
import cairo
from supper import DISHES, NAMES, WELLS, last_lights, read_recipe, replay

ROOT = Path(__file__).resolve().parents[1]
INK='#242e2a'
MOSS='#375f51'
RED='#a13f2d'
LIGHT='#d9e1d8'
PALE='#f2f4ee'
PAPER='#fffefa'
GREY='#626962'
SANS='Noto Sans CJK SC'
SERIF='Noto Serif CJK SC'
MONO='DejaVu Sans Mono'
WISHES='藕鱼笋芋菇豆'
GUEST_LINES=('留给我一片桂花藕。','要鱼肚上那一口。','笋尖最脆。','芋艿趁烫夹。','面筋得吃透汤的。','船开前想吃毛豆。')


def color(c,h):
    c.set_source_rgb(*[int(h[i:i+2],16)/255 for i in (1,3,5)])


def txt(c,x,y,msg,size=18,ink=INK,font=SANS,bold=False,align='left'):
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    advance = c.text_extents(str(msg)).x_advance
    x -= advance*{'center':.5,'right':1,'left':0}[align]
    c.move_to(x,y+size*1.05)
    color(c,ink)
    c.show_text(str(msg))


def line(c,x,y,X,Y,ink=INK,w=1,dash=None):
    c.save(); c.set_line_width(w); c.set_dash(dash or [])
    color(c,ink); c.move_to(x,y); c.line_to(X,Y); c.stroke(); c.restore()


def rect(c,x,y,w,h,fill=None,stroke=None,lw=1):
    c.rectangle(x,y,w,h)
    if fill: color(c,fill); c.fill_preserve()
    if stroke: color(c,stroke); c.set_line_width(lw); c.stroke_preserve()
    c.new_path()


def circ(c,x,y,r,fill=None,stroke=None,lw=1):
    c.new_path()
    c.arc(x,y,r,0,math.tau)
    if fill: color(c,fill); c.fill_preserve()
    if stroke: color(c,stroke); c.set_line_width(lw); c.stroke_preserve()
    c.new_path()


def xy(cx,cy,r,degree):
    return cx+r*math.sin(math.radians(degree)),cy-r*math.cos(math.radians(degree))


def arrow(c,x,y,degree,ink=MOSS):
    a=xy(x,y,7,degree)
    b=xy(x,y,6,degree+145)
    d=xy(x,y,6,degree-145)
    c.move_to(*a); c.line_to(*b); c.line_to(*d); c.close_path(); color(c,ink); c.fill()


def head(c,page,section,title,subtitle):
    rect(c,0,0,840,1188,'#ffffff')
    txt(c,49,32,'饭桌小品　／　转到你跟前',16,MOSS,bold=True)
    txt(c,791,35,f'PNP    {page:02d} / 05',15,GREY,MONO,align='right')
    line(c,49,65,791,65,INK,2)
    txt(c,47,77,title,48,INK,SERIF,True)
    txt(c,790,109,section,17,RED,bold=True,align='right')
    txt(c,50,159,subtitle,18,GREY)


def foot(c,words):
    line(c,49,1117,791,1117,MOSS,1)
    txt(c,50,1133,words,15,GREY)
    txt(c,790,1134,'六 席 共 餐',15,MOSS,bold=True,align='right')


def seat(c,x,y,i):
    txt(c,x,y-23,f'{i+1}　{NAMES[i]}',24,INK,SERIF,True,'center')
    txt(c,x,y+11,'想吃 '+WISHES[i],17,MOSS,align='center')


def board(c):
    head(c,1,'固定底盘','转到你跟前','一人主持 · 六位宾客 · 三轮九回合　　　　　　　　　　　A4 单面，按实际大小打印')
    cx,cy,r=420,539,246
    circ(c,cx,cy,r+13,None,MOSS,2)
    circ(c,cx,cy,r,None,GREY,1)
    for degree in range(0,360,3):
        outer=r+10 if degree%30==0 else r+5
        a=xy(cx,cy,r+1,degree); b=xy(cx,cy,outer,degree)
        line(c,*a,*b,MOSS,2 if degree%30==0 else .7)
    circ(c,cx,cy,9,None,MOSS,1)
    line(c,cx-12,cy,cx+12,cy,MOSS); line(c,cx,cy-12,cx,cy+12,MOSS)
    txt(c,cx,cy-92,'内盘覆盖区',29,GREY,SERIF,align='center')
    txt(c,cx,cy+23,'两张圆心重合',16,GREY,align='center')
    for i in range(6):
        degree=i*60
        sx,sy=xy(cx,cy,307,degree)
        if i in (1,2): sx += 26
        if i in (4,5): sx -= 26
        seat(c,sx,sy,i)
        ax,ay=xy(cx,cy,r+23,degree); arrow(c,ax,ay,degree+180)
    line(c,52,899,788,899,INK)
    for x,num,title,detail in [(52,'01','备一桌','剪第 2 页内盘与菜签。'),(303,'02','定方向','纸扣穿圆心，A 对 1 席。'),(554,'03','开菜单','第 4 或 5 页摆初盘。')]:
        txt(c,x,925,num,15,RED,MONO,True); txt(c,x,953,title,26,INK,SERIF,True)
        txt(c,x,997,detail,16,GREY)
    line(c,554,1069,754,1069,INK,2)
    for x in (554,754): line(c,x,1063,x,1075,INK,2)
    txt(c,52,1054,'没有纸扣？用指尖压住圆心，另一只手拨内盘。',17,MOSS)
    txt(c,654,1074,'50 mm 校准线',13,GREY,align='center')
    foot(c,'底盘留整张。席位与三角指针始终固定。')


def rotor(c,cx,cy,r=246):
    circ(c,cx,cy,r,'#ffffff',INK,2.4)
    circ(c,cx,cy,r-10,None,MOSS,1.2)
    for i in range(6):
        deg=i*60
        x,y=xy(cx,cy,r-10,deg+30); X,Y=xy(cx,cy,38,deg+30)
        line(c,x,y,X,Y,MOSS,1.3)
        x,y=xy(cx,cy,r-35,deg); circ(c,x,y,17,PALE,MOSS,1)
        txt(c,x,y-13,WELLS[i],20,INK,MONO,True,'center')
        x,y=xy(cx,cy,r-69,deg)
        arrow(c,*xy(cx,cy,r-15,deg),deg)
    circ(c,cx,cy,39,'#ffffff',MOSS,1.4); circ(c,cx,cy,6,None,INK)
    line(c,cx-10,cy,cx+10,cy,INK); line(c,cx,cy-10,cx,cy+10,INK)


def cut_page(c):
    head(c,2,'活动部件','剪下这一圈','只沿最外圆与下面的小格边线剪开。A–F 随内盘转动，菜签和份签放在同一扇格。')
    rotor(c,420,449)
    txt(c,50,710,'菜签',25,INK,SERIF,True); txt(c,135,722,'同菜可占多格。每一份单放一枚豆子，或用下方的「份」签。',16,GREY)
    left,top=51,765
    for row,d in enumerate(WISHES):
        for col in range(6):
            x=left+col*123; y=top+row*36
            rect(c,x,y,123,36,'#ffffff' if row%2 else PALE,INK,.7)
            txt(c,x+14,y+3,d,21,INK,SERIF,True)
            txt(c,x+50,y+8,DISHES[d][0:2],14,MOSS,align='left')
    for row in range(2):
        for col in range(9):
            x=left+col*82; y=1001+row*39
            rect(c,x,y,82,39,None,GREY,.8); txt(c,x+41,y+7,'● 份',16,INK,align='center')
    foot(c,'分完立即清去该菜签。取出的份签归公用堆，可循环使用。')


def rules(c):
    head(c,3,'规则与席卡','怎么吃这顿饭','一张固定底盘，一张活动内盘，一份菜单。准备剪刀、铅笔、纸扣及份签或干豆。')
    stages=[
      ('摆桌','按菜单的「初盘」将菜签和份签放到 A–F，A 指 1 席。','六人的心愿印在底盘上。拿出席卡，或直接用菜单下方的碗底账。'),
      ('上菜','依本回合那一行，从三道候选中选一道，按数字放足份数。','固定装进字母最靠前的空格，满盘跳过上菜。本行没上的菜弃去。'),
      ('转盘','原地，或顺／逆时针转一格、两格。只动内盘，所有菜跟着走。','顺时针记正，逆时针记负。一格是两个相邻席位间的 60°。'),
      ('夹菜','本回亮起的两席各从正前方夹一份。相邻格够不到，空格记「空」。','分到最后一份立即移走菜签。每人的碗底账记菜字，心愿菜画圈。'),
      ('收席','每三回合为一轮，轮末原样留盘。第九回合夹完一起核账。','六人都吃到至少两份，且各吃过自己的心愿菜，才算全桌达标。')]
    for i,(name,a,b) in enumerate(stages):
        y=213+i*97
        txt(c,52,y+1,f'0{i+1}',17,RED,MONO,True)
        txt(c,103,y-3,name,26,INK,SERIF,True)
        txt(c,187,y,a,17,INK); txt(c,187,y+32,b,16,GREY)
        line(c,53,y+78,787,y+78,LIGHT)
    txt(c,52,705,'试拨',19,RED,bold=True)
    txt(c,120,705,'A 对 1 席时，顺转一格：A 对 2 席，F 对 1 席。',18,INK)
    txt(c,51,760,'六张席卡',27,INK,SERIF,True)
    txt(c,214,773,'可剪下，按席号顺时针摆在客人面前。',16,GREY)
    for i in range(6):
        x=51+(i%3)*246; y=826+(i//3)*127
        rect(c,x,y,246,127,PALE if i%2==0 else '#ffffff',GREY,.9)
        txt(c,x+14,y+11,f'{i+1} 席　{NAMES[i]}',22,INK,SERIF,True)
        txt(c,x+16,y+50,GUEST_LINES[i],16,MOSS)
        txt(c,x+16,y+83,'心愿　'+DISHES[WISHES[i]],16,INK,bold=True)
    foot(c,'剩菜留在内盘；夹到非心愿菜仍计一份。禁止额外挪菜、挑食或跨席。')


def recipe_page(c,recipe,num):
    head(c,num,'基础菜单' if num==4 else '挑战菜单',recipe.title,recipe.intro)
    # Top-down arrangement matches the fixed tabletop; A is printed at the top.
    center=(187,275)
    coords=((187,210),(278,243),(278,306),(187,337),(96,306),(96,243))
    circ(c,*center,51,None,MOSS,1)
    for i,((x,y),item) in enumerate(zip(coords,recipe.initial)):
        line(c,*center,x,y,MOSS,1)
        rect(c,x-44,y-16,88,32,'#ffffff',MOSS,1)
        value=f'{item[0]}×{item[1]}' if item else '空'
        txt(c,x,y-12,f'{WELLS[i]} {value}',18,INK,bold=True,align='center')
    circ(c,*center,18,PALE,MOSS,1)
    txt(c,center[0],center[1]-9,'心',15,MOSS,align='center')
    txt(c,358,203,'照图摆初盘',24,INK,SERIF,True)
    txt(c,358,248,'A 向上对外婆，D 向下对舅舅。',18,INK)
    a,b=recipe.lights[0]
    txt(c,358,281,f'首回亮席为{NAMES[a]}、{NAMES[b]}。',18,INK)
    txt(c,358,314,'先上菜，再转盘，最后才各夹一份。',17,GREY)
    txt(c,51,358,'九回菜序',27,INK,SERIF,True)
    txt(c,233,372,'圈选一菜，记录转格、A 指席号；满盘时三个菜号都划去。',16,GREY)
    cells=(75,185,337,428,519,637,742)
    rect(c,52,423,736,40,MOSS)
    for x,label in zip(cells,('回','亮席','①','②','③','转格','A 对席')):
        txt(c,x,430,label,17,'#ffffff',bold=True,align='center')
    for t,(lights,opts) in enumerate(zip(recipe.lights,recipe.offers)):
        y=464+t*42
        if (t//3)%2==0: rect(c,52,y,736,42,PALE)
        txt(c,cells[0],y+6,f'{t+1:02d}',17,RED,MONO,True,'center')
        txt(c,cells[1],y+5,' · '.join(NAMES[i] for i in lights),18,INK,align='center')
        for x,(d,n) in zip(cells[2:5],opts): txt(c,x,y+5,f'{d}×{n}',18,INK,align='center')
        for x in cells[5:]: line(c,x-25,y+31,x+25,y+31,GREY,.8)
        if t%3==2: line(c,52,y+42,788,y+42,MOSS,1.2)
    txt(c,51,863,'碗底账',25,INK,SERIF,True)
    txt(c,187,875,'依亮席次序记三筷。空盘写「空」，吃到心愿圈该字。',16,GREY)
    for i,name in enumerate(NAMES):
        x=52+(i%3)*246; y=923+(i//3)*79
        rect(c,x,y,246,79,None,GREY,.8)
        txt(c,x+10,y+6,f'{i+1} {name}　愿{recipe.wishes[i]}　末亮 {last_lights(recipe)[i]:02d}',15,MOSS,bold=True)
        for j in range(3):
            line(c,x+17+j*72,y+62,x+62+j*72,y+62,INK,.8)
    txt(c,52,1088,'想试另一手？留好圈选菜号与正负转格，照前几回重摆，再换一道菜或一个转向。',15,GREY)
    foot(c,'核账：三筷中至少两份实菜，而且至少有一个圈。六席全部达标即胜。')


def make_book(path):
    surface=cairo.PDFSurface(str(path),210*72/25.4,297*72/25.4)
    surface.set_metadata(cairo.PDF_METADATA_CREATE_DATE,'2026-12-02T00:00:00Z')
    surface.set_metadata(cairo.PDF_METADATA_TITLE,'转到你跟前 | 六席九回合可打印桌游')
    for draw in (board,cut_page,rules,lambda c:recipe_page(c,read_recipe(ROOT/'recipes/river.json'),4),
                 lambda c:recipe_page(c,read_recipe(ROOT/'recipes/ferry.json'),5)):
        c=cairo.Context(surface); c.scale(72/25.4/4,72/25.4/4); draw(c); c.show_page()
    surface.finish()


if __name__=='__main__':
    make_book(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'print/supper-a4.pdf')
