"""A working rehearsal leaf, with the same crease positions as the three artworks."""
import fitz
from plates import A, M, B, W, H, Drawing, INK, RED, SERIF, MONO

PT = 72 / 25.4


def registration(d, y, color):
    # Each semicircle ends on its registration point. The fold completes it.
    for x,sign in ((A,-1),(B,1)):
        d.path(f"M{x} {y-3.8} a3.8 3.8 0 0 {int(sign>0)} 0 7.6",stroke=color,width=.7)
        d.line(x+sign*.15,y,x+sign*5.5,y,color,.42)
        d.line(x,y-2,x,y+2,color,.45)


def side_profile(d, x, y, state):
    # A fixed left wing, a reversed middle layer and a parallel right wing.
    if state=="flat":
        parts=("M0 0 h8","M8 0 h6","M14 0 h13")
    elif state=="tuck":
        parts=("M0 0 h8","M8 0 v6","M8 6 h13")
    else:
        parts=("M0 0 h8","M8 0 L2 1.2","M2 1.2 L15 2.4")
    d.start(f'transform="translate({x} {y})"')
    for path,col in zip(parts,(INK,RED,INK)):
        d.path(path,stroke=col,width=.75)
    d.circle(8,0,.75,RED)
    d.end()


def guide_svg():
    d=Drawing()
    d.add('<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">')
    d.txt(10,16,"折起站台   /   试折单",3.6,weight="bold")
    d.txt(287,16,"PRACTICE LEAF",3.1,family=MONO,anchor="end",spacing=.4)
    d.line(10,20,287,20,INK,.4)
    d.txt(10,38,"先试这一折",10.4,family=SERIF,weight="bold")
    d.txt(287,37,"让钟面合圆，再读正篇。",4.8,family=SERIF,anchor="end")
    for y,col in ((48,RED),(175,INK)):
        registration(d,y,col)
    for x,heading in ((A,"A"),(M,"M"),(B,"B")):
        for y,dy in ((7,1),(202,-1)):
            d.path(f"M{x-1} {y} H{x+1} L{x} {y+dy*1.6}Z",INK)
            d.line(x,y+2.5*dy,x,y+4.2*dy,INK,.3)
        d.txt(x+2,9.3,heading,2.8,family=MONO)
        d.txt(x+2,202.4,heading,2.8,family=MONO)
    d.txt(10,50,"上靶  /  闭合成朱红圆环",3.2,color=RED,weight="bold")
    d.txt(287,176,"下靶  /  闭合成墨色圆环",3.2,anchor="end",weight="bold")
    d.txt(10,72,"17:42",5.2,family=MONO)
    d.txt(10,79,"左半钟面",3.55)
    d.txt(287,72,"岸西站",5.2,anchor="end",family=SERIF,weight="bold")
    d.txt(287,79,"右半钟面",3.55,anchor="end")
    d.txt(99,59,"侧面看纸褶",4.4,family=SERIF,weight="bold")
    for x,phrase,phase in ((99,"展开","flat"),(134,"沉下中段","tuck"),(171,"压平","closed")):
        side_profile(d,x,72,phase)
        d.txt(x,86,phrase,3.1)
    d.line(10,95,287,95,INK,.35)
    d.txt(10,107,"先找两道折痕",5.3,family=SERIF,weight="bold")
    for y,s in ((119,"正面朝上。连接上下两个 A，"),(126,"把右边翻到纸背，压痕后摊开。"),
                (138,"连接上下两个 M，这次向正面折。"),(145,"摊开，把两痕之间的纸收回背面。")):
        d.txt(10,y,s,3.1)
    d.txt(287,107,"再看两个靶心",5.3,family=SERIF,weight="bold",anchor="end")
    for y,s in ((119,"左手按住 A，把 B 移到 A。"),(126,"上、下两个半环应同时接成圆。"),
                (138,"仅一端对齐时，先摊开重对上下标。"),(145,"两端都偏时，重新核对 M 折线。")):
        d.txt(213,y,s,3.1)
    d.txt(99,107,"同一钟面，三种折法",4.4,family=SERIF,weight="bold")
    d.txt(99,114,"三图由原画实尺裁取，改变中折线 M 的位置。",3.0)
    for x,label in ((114,"M 左移 1 mm"),(148.5,"M 居中"),(183,"M 右移 1 mm")):
        d.txt(x,151.6,label,3.1,anchor="middle")
    d.txt(148.5,161,"A 固定时，M 横移 1 mm，两翼相差 2 mm。",3.15,anchor="middle")
    d.line(10,184,287,184,INK,.35)
    d.txt(10,192,"横向单面，按实际大小打印。下尺应为 50 mm。",3)
    d.line(10,198,60,198,INK,.4)
    for x in range(10,61,5):
        d.line(x,198,x,196.3 if x%10==0 else 197.3,INK,.35)
    d.txt(287,194,"打开这张纸，换第一幕。",3.5,anchor="end")
    d.add("</svg>")
    return "\n".join(d.parts)


def rect_mm(values):
    return fitz.Rect(*(v*PT for v in values))


def add_clock_clips(guide, original):
    source=original[0]
    sx,sy=source.rect.width/W,source.rect.height/H
    def clip(target, bounds):
        rr=fitz.Rect(bounds[0]*sx,bounds[1]*sy,bounds[2]*sx,bounds[3]*sy)
        guide.show_pdf_page(rect_mm(target),original,0,clip=rr,keep_proportion=False)
    # Full-size sample panels; the art is taken directly from the actual first PDF leaf.
    clip((A-15,61,A,85),(A-15,56,A,80))
    clip((B,61,B+15,85),(B,56,B+15,80))
    for x,offset in ((114,-1),(148.5,0),(183,1)):
        # The visible right source at the fixed left seam is 2*M'−A = B + 2*offset.
        entry=B+2*offset
        clip((x-12,121,x,145),(A-12,56,A,80))
        clip((x,121,x+12,145),(entry,56,entry+12,80))
