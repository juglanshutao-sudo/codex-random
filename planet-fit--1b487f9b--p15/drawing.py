"""A4 横向检查图。viewBox 的一个单位为纸面 1 mm。"""
import math
from fractions import Fraction as F
from xml.sax.saxutils import escape


def svg(report):
    s,p,r,m = (report[k] for k in ("sun","planet","ring","module_mm"))
    ink, muted, teal, rust = "#203b43", "#527079", "#167369", "#a14024"
    elements = ['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">',
                '<title>行星合齿 · 装配核对图</title>',
                '<rect width="297" height="210" fill="#faf9f2"/>',
                '<g font-family="Noto Sans CJK SC,Microsoft YaHei,sans-serif">']
    def text(x,y,content,size=3.1,color=ink,weight="normal",anchor="start"):
        elements.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(content))}</text>')
    def line(x,y,xx,yy,c=muted,w=.28,dash=""):
        elements.append(f'<path d="M{x:.4f},{y:.4f} L{xx:.4f},{yy:.4f}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash or "none"}"/>')
    def circle(x,y,rad,c,w=.35,fill="none",dash=""):
        elements.append(f'<circle cx="{x:.4f}" cy="{y:.4f}" r="{rad:.4f}" stroke="{c}" stroke-width="{w}" fill="{fill}" stroke-dasharray="{dash or "none"}"/>')
    def radial(x,y,radius,turn):
        t=math.tau*float(turn)
        return x+radius*math.cos(t), y-radius*math.sin(t)
    def ticks(x,y,radius,end,count,orientation,c):
        segments = []
        for k in range(count):
            a=float(orientation)+k/count
            xx,yy=radial(x,y,radius,a)
            x2,y2=radial(x,y,end,a)
            segments.append(f"M{xx:.4f},{yy:.4f}L{x2:.4f},{y2:.4f}")
        elements.append(f'<path d="{" ".join(segments)}" stroke="{c}" stroke-width=".30"/>')

    text(10,10,"传 动 工 程   /   几 何 实 验",3,teal,"bold")
    text(10,24,"行星合齿",9,ink,"bold")
    text(58,23,"全圈重排核对图" if "layout" in report else "装配核对图",5,muted)
    text(287,14,f"S {s}  /  P {p}  /  R {r}",6,ink,"bold","end")
    text(287,23,f"共模数 {m:g} mm   ·   直齿   ·   零变位",3.3,muted,anchor="end")
    line(10,30,287,30,ink,.65)
    text(10,40,"轴向正视",4.3,ink,"bold")
    text(37,40,"从右向上逆时针计角",3,muted)
    cx,cy=86,113
    extent=max(r/2+1,(s+p)/2+p/2+1)
    unit=63/extent   # paper mm per module
    scale=unit/m
    A=(s+p)*unit/2
    P=p*unit/2
    for dx,dy in ((69,0),(0,67)):
        line(cx-dx,cy-dy,cx+dx,cy+dy,"#bdc9c4",.2,"3,1,0.5,1")
    circle(cx,cy,A,"#acc1b8",.26,dash="2,1.5")
    circle(cx,cy,r*unit/2,muted,.28,dash="1.4,1")
    circle(cx,cy,(r/2-1)*unit,ink,.50)
    ticks(cx,cy,(r/2-1)*unit,r*unit/2,r,F(report["ring_orientation"]),ink)
    circle(cx,cy,(s/2+1)*unit,teal,.45)
    circle(cx,cy,s*unit/2,teal,.26,dash="1.4,1")
    ticks(cx,cy,s*unit/2,(s/2+1)*unit,s,F(report["sun_orientation"]),teal)
    centers=[]
    for h in report["holes"]:
        x,y=radial(cx,cy,A,F(h["turn"]))
        centers.append((x,y))
        c=teal if h["ring_residue"]=="0" else rust
        circle(x,y,P+unit,c,.5)
        circle(x,y,P,c,.26,dash="1.4,1")
        ticks(x,y,P,P+unit,p,F(h["planet_orientation"]),c)
    worst=report["worst"]
    if worst:
        i,j=worst["i"]-1,worst["j"]-1
        line(*centers[i],*centers[j],muted if worst["state"]=="分离" else rust,.45,"1,.8")
    for i,(x,y) in enumerate(centers,1):
        circle(x,y,2.5,ink,.26,"#faf9f2")
        text(x,y+1,str(i),3,ink,"bold","middle")
    circle(cx,cy,.65,teal,.2,teal)
    line(165,35,165,184,"#b5c2bb")
    text(173,40,"装配条件",4.3,ink,"bold")
    for y,key,title,value in [(51,"coaxial","同轴中心距",f"偏差 {report['radial_error_mm']:+.5g} mm" if r>p else "R≤P，无法内啮合"),
                               (61,"phase","内外啮合相位",f"{sum(h['ring_residue']=='0' for h in report['holes'])} / {len(centers)} 孔对齐"),
                               (71,"clear","齿顶包络",f"最小 {worst['tip_gap_mm']:+.6g} mm" if worst else "单孔，无点对")]:
        ok=report[key]
        text(173,y,"通过" if ok else "未过",3.4,teal if ok else rust,"bold")
        text(187,y,title,3.4)
        text(286,y,value,3.4,ink,anchor="end")
    line(173,76,287,76)
    text(173,84,"孔号",3,muted)
    text(188,84,"角位 / 圈",3,muted)
    text(237,84,"内齿圈侧余数 / 齿",3,muted)
    for i,h in enumerate(report["holes"]):
        y=91+4.8*i
        text(173,y,h["id"],3.2,ink,"bold")
        text(188,y,h["turn"],3.15)
        residue=h["ring_residue"]
        text(237,y,residue,3.15 if len(residue)<16 else 2.6,teal if residue=="0" else rust)
    alt = report.get("replacement")
    if alt:
        line(173,147,287,147)
        text(173,153,f"孔 {alt['hole']} 的近邻换位 · 新角 / 转角（圈） / 与固定孔净距",2.9,teal,"bold")
        for j,c in enumerate(alt["choices"][:2]):
            text(173,159+j*5,c["turn"],2.8)
            text(216,159+j*5,c["delta"],2.8)
            text(286,159+j*5,f"{c['moving_tip_gap_mm']:+.5g} mm",2.8,anchor="end")
        if not alt["choices"]:
            message = "单孔角位自由" if len(centers)==1 and report["coaxial"] else "没有可行格点，详见数值报告"
            text(173,160,message,3,muted)
    if "layout" in report:
        layout=report["layout"]
        line(173,147,287,147)
        text(173,153,f"重排证据 · 全圈 {layout['grid']} 格  /  理想容量 {layout['capacity']} 孔",3.2,teal,"bold")
        text(173,159,"孔间弧长（格）  "+"  ·  ".join(map(str,layout["interval_ticks"])),2.9)
        if layout["max_min_ticks"] is not None:
            text(173,165,f"最短弧上限 {layout['max_min_ticks']} 格    最优最小净距 {layout['best_min_gap_mm']:+.6g} mm",3.0)
    text(173,171,"孔 1 定相；每颗行星先对准太阳轮。",3.1,muted)
    text(173,176,"内齿圈侧余数为零时，两副啮合同时成立。",3.1,muted)
    text(173,182,f"图上 1 mm 对应实物 {1/scale:.5g} mm。",3.1,muted)
    line(10,188,287,188,ink,.55)
    text(10,195,"实线  齿顶圆     虚线  节圆     短刻  齿中心方向",3.1)
    text(10,202,"点线连接最紧的孔对；图中齿刻为相位示意。",3.1,muted)
    line(218,198,268,198,ink,.4)
    for x in (218,268):
        line(x,196.5,x,199.5,ink,.4)
    text(243,194,"纸面校准 50 mm",3.1,muted,anchor="middle")
    elements.append('</g></svg>')
    return "\n".join(elements)+"\n"
