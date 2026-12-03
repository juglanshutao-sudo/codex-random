"""Render a still from an actual replay, between rotation and the two bites."""
import json
import math
import sys
from pathlib import Path
import cairo
from press import INK,MOSS,RED,LIGHT,PALE,PAPER,GREY,SANS,SERIF,MONO,ROOT,circ,color,line,rect,txt,xy,arrow
from supper import WELLS,NAMES,read_recipe,replay,step,meals

def curve(c, x,y, points, fill=None, stroke=MOSS, width=2):
    c.new_path()
    c.move_to(x,y)
    for p in points:
        if len(p)==6: c.curve_to(*p)
        else: c.line_to(*p)
    if fill:
        c.close_path(); color(c,fill); c.fill_preserve()
    color(c,stroke); c.set_line_width(width); c.stroke()


def food(c,x,y,d):
    c.save(); c.translate(x,y); c.scale(.78,.78)
    if d=='豆':
        curve(c,-30,12,[(-29,-7,-12,-20,12,-16),(22,-15,27,-22,29,-24),(35,-1,7,17,-17,19),(-26,16,-29,16,-30,12)],'#d1ddba')
        for X,Y in [(-15,8),(0,1),(15,-7)]: circ(c,X,Y,5,'#f6f4df',MOSS,1.5)
    elif d=='笋':
        curve(c,-25,17,[(-19,1,2,-18,24,-25),(25,-12,24,8,12,21),(-3,28,-18,24,-25,17)],'#d4d6a5')
        for A,B in [((-17,8),(14,19)),((-6,-3),(21,7)),((7,-14),(25,-6))]: line(c,*A,*B,MOSS,1.4)
    elif d=='鱼':
        curve(c,-27,0,[(-13,-16,4,-17,19,-5),(30,-14),(29,11),(18,4),(0,18,-15,15,-27,0)],'#b7d3cc')
        curve(c,-12,-10,[(-5,-3,-5,4,-12,11)],None,MOSS,1.5); circ(c,-17,-2,2.5,MOSS)
    elif d=='芋':
        for X,Y,R in [(-12,5,15),(8,1,20)]:
            circ(c,X,Y,R,'#d5c7b5',MOSS,2)
            curve(c,X-9,Y-3,[(X-4,Y,X+3,Y,X+8,Y-4)],None,MOSS,1.4)
            curve(c,X-8,Y+4,[(X-4,Y+7,X+3,Y+7,X+7,Y+4)],None,MOSS,1.4)
    elif d=='菇':
        for X,Y,S in [(-14,7,.68),(8,-1,1)]:
            c.save(); c.translate(X,Y); c.scale(S,S)
            curve(c,-5,-2,[(-5,13),(-1,17,6,17,7,12),(5,-2)],'#e9e1c9')
            curve(c,-23,0,[(-23,-12,-12,-23,0,-23),(12,-23,23,-12,24,0),(13,7,-13,7,-23,0)],'#c4bba3')
            c.restore()
    else:
        circ(c,0,0,22,'#e8d4c3',MOSS,2)
        for j in range(6):
            a,b=xy(0,0,12,j*60); circ(c,a,b,3,PAPER,MOSS,1)
    c.restore()


def render(out):
    recipe=read_recipe(ROOT/'recipes/ferry.json')
    moves=json.loads((ROOT/'replays/ferry-win.json').read_text())['moves']
    state,_=replay(recipe,moves[:5])
    after,event=step(recipe,state,*moves[5])
    board=list(state.platter)
    w,d,n=event['loaded']
    board[WELLS.index(w)]=(d,n)
    final,events=replay(recipe,moves)
    rows=meals(events)
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,1280,820)
    c=cairo.Context(surface)
    rect(c,0,0,1280,820,'#f7f5eb')
    line(c,44,70,1236,70,INK,2)
    txt(c,44,25,'转到你跟前',23,MOSS,SERIF,True)
    txt(c,1236,33,'赶末班渡船　／　胜局回放',17,MOSS,align='right')
    txt(c,43,89,'留一碟给阿桥',51,INK,SERIF,True)
    txt(c,46,163,'第六回 · 菇已上桌，内盘停在原位。两双筷子即将落下。',19,GREY)
    line(c,744,219,744,758,'#c9caba',1.3)
    cx,cy,r=388,475,197
    circ(c,cx,cy,r+13,'#fdfbf1',MOSS,2)
    for deg in range(0,360,3):
        line(c,*xy(cx,cy,r+4,deg),*xy(cx,cy,r+(11 if deg%30==0 else 7),deg),MOSS,1)
    circ(c,cx,cy,r,'#fefdf7',MOSS,2)
    for i in range(6):
        deg=(i+after.heading)*60
        line(c,*xy(cx,cy,26,deg+30),*xy(cx,cy,r,deg+30),'#9bafa2',1.2)
        X,Y=xy(cx,cy,r-24,deg)
        circ(c,X,Y,14,PALE,MOSS,1)
        txt(c,X,Y-10,WELLS[i],15,INK,MONO,True,'center')
        X,Y=xy(cx,cy,114,deg)
        if board[i]:
            name,count=board[i]
            c.save(); c.translate(X,Y); c.scale(1.40,.82)
            circ(c,0,0,35,'#edeedf','#9fae9a',1.4)
            circ(c,0,0,30,None,'#bac0ac',1.0); c.restore()
            food(c,X,Y-3,name)
            txt(c,X,Y+28,f'{name} × {count}',17,INK,bold=True,align='center')
        else: txt(c,X,Y-13,'空',19,GREY,align='center')
    circ(c,cx,cy,26,'#f4edd7',MOSS,1.4); circ(c,cx,cy,6,MOSS)
    for i in range(6):
        deg=i*60; X,Y=xy(cx,cy,246,deg)
        if i in (1,2): X+=48
        if i in (4,5): X-=48
        hot=i in recipe.lights[5]
        if hot:
            rect(c,X-56,Y-22,112,42,MOSS)
            txt(c,X,Y-17,f'{i+1}　{NAMES[i]}',22,'#ffffff',SERIF,True,'center')
        else: txt(c,X,Y-20,f'{i+1}　{NAMES[i]}',22,INK,SERIF,True,'center')
        txt(c,X,Y+(8 if i in (0,3) else 24),('亮席 · ' if hot else '')+'愿'+recipe.wishes[i],15,RED if hot else GREY,align='center')
        arrow(c,*xy(cx,cy,r+23,deg),deg+180,RED if hot else MOSS)
    x=778
    txt(c,x,219,'为什么留这碟菜',28,INK,SERIF,True)
    for i,(turn,caption,detail) in enumerate([
        ('04','A 格装豆一份','本回只有外婆、舅舅夹菜，毛豆留在 A。'),
        ('05','顺转一格','A 对 6 席。阿桥这回还没举筷。'),
        ('06','停盘，阿桥夹豆','这是他最后一次亮席。阿岑同时夹到芋。')]):
        y=284+i*78; txt(c,x,y,turn,21,RED,MONO,True)
        txt(c,x+62,y-4,caption,22,INK,bold=True); txt(c,x+62,y+28,detail,17,GREY)
    line(c,x,530,1235,530,MOSS)
    txt(c,x,546,'第九回收席',26,INK,SERIF,True)
    txt(c,1235,557,'六人的碗底账',16,MOSS,align='right')
    for i,bowl in enumerate(rows):
        X=x+(i%2)*232; Y=612+(i//2)*43
        txt(c,X,Y,NAMES[i],18,GREY); txt(c,X+60,Y,bowl,20,INK,SERIF,True)
    line(c,44,760,1236,760,MOSS)
    txt(c,46,778,'「空」表示那次没有夹到菜。阿满吃了两份，第一筷就是心愿菇。',17,MOSS)
    txt(c,1235,780,'第 6 回落筷前　／　A → 6 席',16,GREY,align='right')
    surface.write_to_png(str(out))


if __name__=='__main__':
    render(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evidence/supper-in-play.png')
