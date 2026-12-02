"""Render the A4 field book from the same lake and state machine as the referee."""
import argparse

from pathlib import Path

import fitz
import floe


def rgb(hexcode):
    return tuple(bytes.fromhex(hexcode)[i]/255 for i in range(3))


INK, BLUE, RUST = map(rgb, ['18343e','366570','9b482b'])
PALE, MIST, GRID, WHITE = map(rgb, ['f5f2e9','eef5f2','a8babb','ffffff'])
CJK = fitz.Font('cjk').buffer
CHARTS = {
    9: ('白桦浅湾', '浅湾补给充足，先试着带回两份样本。'),
    5: ('冰脊交汇处', '交汇站可以再次经过。用另一条冰线离开。'),
    22: ('北岬折返线', '远岸样本价值高。先找出连接营地的两条不同冰线。'),
    17: ('暮色观测区', '两处补给都在图上。能否让最后一份口粮恰好够用？')
}


def txt(p, x, y, value, size=12, font='FieldCJK', color=INK):
    p.insert_text((x,y),str(value),fontname=font,fontsize=size,color=color)


def line(p, a, b, color=INK, width=1):
    p.draw_line(a,b,color=color,width=width)


def box(p, rect, fill=None, color=None, width=1):
    p.draw_rect(fitz.Rect(*rect),color=color,fill=fill,width=width)


def poly(p, points, fill, outline=None, width=1):
    p.draw_polyline(points+[points[0]],color=outline,fill=fill,width=width)


def page(doc):
    p=doc.new_page(width=595.28,height=841.89)
    p.insert_font(fontname="FieldCJK",fontbuffer=CJK)
    return p


def frame(p, tag, folio):
    line(p,(38,38),(557,38),INK,1.8)
    txt(p,38,56,'FLOE SURVEY   /   FIELD CARTOGRAPHY',9,'cour',BLUE)
    txt(p,417,56,tag,10,'cobo',BLUE)
    line(p,(38,799),(557,799),GRID,.7)
    txt(p,38,818,'冰湖测线   /   单人野外调查册',10,color=BLUE)
    txt(p,453,818,folio,10,'cour',BLUE)


def mark(p,x,y,letter,kind,val=None,claimed=False):
    if kind == 'camp':
        poly(p,[(x,y-18),(x+19,y+14),(x-19,y+14)],INK)
        txt(p,x-5,y+9,letter,16,'hebo',WHITE)
    else:
        stroke = RUST if kind=='sample' else BLUE
        fill=WHITE
        if kind=='cache':
            box(p,(x-13,y-13,x+13,y+13),fill,stroke,2)
        else:
            p.draw_circle((x,y),13 if kind=='sample' else 10,color=stroke,fill=fill,width=2 if kind=='sample' else 1)
        txt(p,x-5.4,y+5.6,letter,15,'hebo',INK)
        if val is not None:
            label=str(val)
            box(p,(x+9,y-28,x+38,y-13),PALE if kind=='sample' else WHITE,stroke,.9)
            txt(p,x+15,y-17,label,11,'hebo',stroke)
            if claimed:
                line(p,(x+10,y-14),(x+36,y-26),RUST,1.7)


def map_area(p, lake, trace):
    left,top,right,bottom=38,172,557,490
    box(p,(left,top,right,bottom),MIST,GRID,.75)
    # Soft shoreline hatching only at the perimeter, well outside the network.
    for x,y,flip in [(47,183,1),(514,474,-1)]:
        for i in range(7):
            length=18-i*1.8
            line(p,(x+i*5,y),(x+i*5+5,y+length*flip),GRID,.6)
    txt(p,50,477,'L A K E   S E C T O R',7,'cour',BLUE)
    coords={s:(103+(i%4)*127,227+(i//4)*100) for i,s in enumerate(floe.STATIONS)}
    for link in lake.edges:
        a,b=[coords[v] for v in link]
        color=RUST if link in trace.used else INK
        line(p,a,b,color,2 if link in trace.used else 1.45)
        if link in trace.used:
            mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2
            line(p,(mx-5,my+5),(mx+5,my-5),color,1.8)
            line(p,(mx+2,my+5),(mx+12,my-5),color,1.8)
    for s,(x,y) in coords.items():
        kind='camp' if s==floe.CAMP else 'cache' if s in lake.caches else 'sample' if s in lake.samples else 'station'
        val='+2' if kind=='cache' else lake.samples.get(s)
        mark(p,x,y,s,kind,val,s in trace.route)


def route_sheet(doc,lake,number,route):
    p=page(doc)
    title,prompt=CHARTS.get(lake.seed,('未名冰湾','观察补给和样本位置，为队伍留一条返航冰线。'))
    states=floe.replay(lake,route or 'E')
    current=states[-1]
    frame(p,'FL1 / '+str(lake.seed),f'FIELD / {number:02d}')
    txt(p,38,105,title,36)
    txt(p,39,133,prompt,12)
    txt(p,39,160,'测区图  /  出发口粮 6 份',12,color=BLUE)
    txt(p,265,159,'三角营地   带数圆站取样   方站补给   空圆路口',11,color=BLUE)
    map_area(p,lake,current)
    txt(p,38,528,'航迹记录',22)
    txt(p,170,526,'每步写下到达站与剩余口粮，在走过的线上划两道斜杠。',11)
    cell=44
    for i in range(11):
        x=71+i*cell
        txt(p,x+8,551,'S' if i==0 else str(i).zfill(2),9,'cour',BLUE)
        box(p,(x,557,x+cell,607),None,GRID,.6)
        line(p,(x,582),(x+cell,582),GRID,.6)
        if i<len(states):
            txt(p,x+14,575,states[i].route[-1],14,'hebo')
            txt(p,x+14,600,states[i].food,13,'cour',BLUE)
    txt(p,38,574,'站号',11)
    txt(p,38,600,'余粮',11)
    landed = current.status == 'landed'
    running = current.status == 'field'
    settlement = not route or landed
    heading = '返航核算' if settlement else '途中记录' if running else '终局记录'
    txt(p,38,644,heading,21)
    txt(p,170,642,'首次回 E 立即结算。至少带回两个不同样点才可记分。',11)
    box(p,(38,660,557,707),PALE)
    txt(p,53,679,'样值合计' if settlement else '携带样值',11,color=BLUE)
    txt(p,197,679,'回营余粮' if settlement else '当前余粮' if running else '最后余粮',11,color=BLUE)
    txt(p,338,679,'入库总分',11,color=BLUE)
    if settlement:
        txt(p,161,696,'+',17,'cour')
        txt(p,301,696,'=',17,'cour')
    if route:
        txt(p,56,700,sum(lake.samples[s] for s in current.bag),16,'cobo')
        txt(p,200,700,current.food,16,'cobo')
        txt(p,341,700,'待结算' if running else str(current.score)+' 分',15)
        txt(p,425,691,floe.STATUS[current.status],13,color=RUST)
        txt(p,38,740,'路线  '+current.route,15)
    else:
        for a,b in [(53,142),(198,280),(339,524)]:
            line(p,(a,698),(b,698),BLUE,.7)
        txt(p,38,739,'样本不足、湖上断路或粮尽，整局记 0 分。',12)
    command_route = current.route if route else 'E' + floe.moves(lake, current)[0]
    txt(p,38,767,f'核对示例   python floe.py replay {lake.seed} {command_route}',10,color=BLUE)


def guide_page(doc):
    p=page(doc)
    frame(p,'MANUAL / FL1','GUIDE / 00')
    txt(p,38,119,'冰湖测线',51)
    txt(p,40,150,'Floe Survey',27,'tiit',RUST)
    txt(p,250,143,'单人纸笔策略游戏   /   一支笔，一张图',14)
    line(p,(38,172),(557,172),INK,1)
    txt(p,38,208,'把样本带回营地',23)
    txt(p,38,235,'从 E 出发，带回至少两个不同样点。回营时，样值与余粮一起计分。',14)
    txt(p,38,267,'01',15,'cobo',RUST)
    txt(p,76,267,'走一段线，扣 1 份粮，在那段线上划两道斜杠。此线双向断开。',13)
    txt(p,38,298,'02',15,'cobo',RUST)
    txt(p,76,298,'首次到达带数值的圆站就采样。方站首次补 2 份粮。站可以重访。',13)
    txt(p,38,329,'03',15,'cobo',RUST)
    txt(p,76,329,'先收样或补粮，再看结局。刚好零粮回营也能结算。',13)
    box(p,(38,357,557,610),MIST,GRID,.7)
    txt(p,54,387,'试走  /  岸边训练环',19)
    txt(p,54,408,'只在这张练习图上，从 4 份口粮开始。',12)
    pts={'A':(86,462),'B':(207,462),'C':(328,462),'E':(86,550),'F':(207,550)}
    for link in ['AB','BC','AE','EF','BF']:
        line(p,pts[link[0]],pts[link[1]],INK,1.5)
    for s,kind,v in [('A','sample',3),('B','cache','+2'),('C','sample',8),('E','camp',None),('F','sample',4)]:
        mark(p,*pts[s],s,kind,v)
    txt(p,373,472,'C 只有一条冰线。',12,color=RUST)
    txt(p,373,498,'取到 8 分样本后，',12)
    txt(p,373,520,'你还能离开吗？',12)
    txt(p,54,591,'先走 E → A → B，此时剩 4 份粮。请从 B 选下一站，再核对下方。',12)
    txt(p,38,649,'核对训练环',19)
    txt(p,38,678,'经 F 回 E，可带回 A 和 F：3 + 4 + 2 份余粮，共 9 分。',13)
    txt(p,38,701,'走到 C 则无完整冰线可离开，本局 0 分。湖上粮尽也记 0 分。',13)
    line(p,(38,724),(557,724),GRID,.7)
    txt(p,38,752,'下一页开始正式任务，每页从 6 份粮出发。',15)
    txt(p,38,777,'按 A4 原尺寸单面打印。重复挑战时用新纸，或垫透明纸划线。',11,color=BLUE)


def build(seeds, tutorial=False, route=None):
    if route is not None and len(seeds)!=1:
        raise ValueError("回放图只接受一个种子")
    with fitz.open() as doc:
        if tutorial:
            guide_page(doc)
        for number, seed in enumerate(seeds,1):
            route_sheet(doc,floe.generate(seed),number,route)
        doc.set_metadata({'title':'冰湖测线 · Floe Survey','author':'Floe Survey'})
        doc.subset_fonts()
        return doc.tobytes(garbage=4,deflate=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description='生成冰湖测线 A4 矢量纸册')
    p.add_argument('output',type=Path)
    p.add_argument('seeds',type=int,nargs='+')
    p.add_argument('--guide',action='store_true',help='附实操教程')
    p.add_argument('--route',help='按一条真实路线填写地图')
    a=p.parse_args()
    try:
        a.output.write_bytes(build(a.seeds,a.guide,a.route.upper() if a.route is not None else None))
    except (ValueError,OSError) as err:
        p.error(str(err))
