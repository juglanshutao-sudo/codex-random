"""An ink-on-paper score. The transparent punched slots match the mathematical disc."""
from html import escape
from math import cos, sin, radians


def draw_plate(score):
    bg, ink, muted = "#f4efdf", "#1c3439", "#4d625f"
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="300mm" height="200mm" viewBox="0 0 1200 800" role="img" aria-labelledby="title desc"><title id="title">{escape(score["title"])} · 孔盘总谱</title><desc id="desc">左为读角盘。右为共轴转速、三个风门和三章排练提示。</desc>',
           f'<rect width="1200" height="800" fill="{bg}"/>']
    def txt(x, y, s, size=15, col=ink, anchor="start", serif=False, bold=False):
        family = "Noto Serif CJK SC,serif" if serif else "Noto Sans CJK SC,sans-serif"
        svg.append(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" fill="{col}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{escape(str(s))}</text>')
    def line(x1,y1,x2,y2,color=muted, width=1, dash=""):
        svg.append(f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
    def circle(x,y,r,fill,stroke="none",width=1):
        svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
    def point(r,a):
        angle = radians(a-90)
        return 280+r*cos(angle),365+r*sin(angle)
    def slot(r,a,width):
        b, c = a-width/2, a+width/2
        p,q,z,w = point(r+7,b), point(r+7,c), point(r-7,c), point(r-7,b)
        return (f'M{p[0]:.3f} {p[1]:.3f}A{r+7} {r+7} 0 0 1 {q[0]:.3f} {q[1]:.3f}'
                f'L{z[0]:.3f} {z[1]:.3f}A{r-7} {r-7} 0 0 0 {w[0]:.3f} {w[1]:.3f}Z')
    txt(48,43,"渡口声学作品集   /   ROTARY STUDY",14, muted)
    txt(1152,43,"孔位与风门总谱     ·     REHEARSAL PLATE",14,muted,"end")
    line(48,61,1152,61)
    txt(46,119,score["title"],48,serif=True,bold=True)
    txt(302,113,score["subtitle"],23,muted,serif=True)
    txt(1152,114,f'{score["duration"]:g} 秒    /    三圈共轴',19,muted,"end")
    line(48,139,1152,139)
    circle(280,365,182,"#dfd7c2",ink,1.8)
    for a in range(0,360,5):
        major = a%45 == 0
        line(*point(184,a),*point(193 if major else 187,a),ink,1.5 if major else .65)
        if major:
            x,y = point(209,a)
            txt(x,y+5,f"{a}°",13,muted,"middle")
    for radius, ring in zip([89,124,159],score["rings"]):
        circle(280,365,radius,"none",ring["color"],22)
        for a in ring["degrees"]:
            svg.append(f'<path d="{slot(radius,a,ring["hole_width"])}" fill="{bg}" stroke="{ink}" stroke-width=".7"/>')
    circle(280,365,48,bg,ink)
    circle(280,365,6,ink)
    txt(280,393,"轴心",13,muted,"middle")
    txt(280,611,"孔位盘  /  顺时针读角",19,ink,"middle",True,True)
    txt(280,639,"白槽为开孔。外缘长刻度每格 45°。",15,muted,"middle")
    x0,x1=608,1148
    total=score["duration"]
    pos=lambda t: x0 + (x1-x0)*t/total
    txt(534,173,"转速与风门",20,ink,serif=True,bold=True)
    txt(x1,172,"横轴为录音时间（秒）",14,muted,"end")
    for t in sorted(set([0,total]+[c["start"] for c in score["chapters"]]+list(range(5,int(total),5)))):
        line(pos(t),215,pos(t),445,"#c6c5b6",.7,"2 4")
        # Label chapter lines and standard 5-second grid where there is enough horizontal room.
        if t in [c["start"] for c in score["chapters"]] or t==total or all(abs(t-u)>1.3 for u in [total]+[c["start"] for c in score["chapters"]]):
            txt(pos(t),205,f'{t:g}',12,muted,"middle")
    def graph(knots, base, height, maximum, color):
        pts = [(pos(t),base-height*v/maximum) for t,v in knots]
        coords = ' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
        svg.append(f'<polygon points="{x0},{base} {coords} {x1},{base}" fill="{color}" opacity=".13"/>')
        svg.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        line(x0,base,x1,base,color,.7)
    vmax = max(v for _,v in score["speed"])
    txt(534,244,"转 / 秒",14)
    txt(534,267,f'0 – {vmax:g}',13,muted)
    graph(score["speed"],277,55,max(vmax,1),ink)
    for i,r in enumerate(score["rings"]):
        y = 330+54*i
        txt(534,y-7,r["name"],17,r["color"],bold=True)
        graph(r["valve"],y,29,1,r["color"])
    for c in score["chapters"]:
        line(pos(c["start"]),214,pos(c["start"]),444,ink,.8,"4 4")
    line(534,466,1152,466)
    for i,c in enumerate(score["chapters"]):
        y=504+54*i
        txt(534,y,f'{int(c["start"])//60:02d}′{c["start"]%60:04.1f}″',14,muted)
        txt(640,y,c["name"],20,ink,serif=True,bold=True)
        txt(815,y,c["line"],16,muted,serif=True)
    line(48,668,1152,668)
    for i,r in enumerate(score["rings"]):
        x=48+380*i
        circle(x+7,705,7,r["color"])
        txt(x+22,712,r["name"],20,r["color"],bold=True)
        txt(x+96,711,f'{len(r["degrees"])} 孔',17)
        txt(x,747,f'孔宽 {r["hole_width"]:g}°   /   喷口 {r["nozzle_width"]:g}°',16,muted)
    line(48,765,1152,765)
    txt(48,787,"孔宽与喷口宽均为圆周角。风门曲线按 0–1 标示。",13,muted)
    txt(1152,787,"FERRY SIREN    /    PERFORMANCE SCORE",12,muted,"end")
    return "".join(svg)+"</svg>\n"
