"""Generate a reproducible SVG directly from the run's station and endpoint data."""
from html import escape
from math import ceil, log10, floor

NAMES = {"station":"逐站等距", "route":"全程相抵", "offset":"同向偏置"}
MODES = {"raw":"原始", "first":"首个双桩", "interpolated":"双桩插值"}
INK="#182f3a"
ACCENT="#116c6b"
RUST="#a94d31"


def extent(vals):
    lo, hi = min(0,*vals), max(0,*vals)
    if hi-lo<1e-6:
        return -1., 1., .5
    target=(hi-lo)/4
    power = 10**floor(log10(target))
    step = next(x for x in (1,2,2.5,5,10) if power*x >= target)*power
    return floor(lo/step)*step, ceil(hi/step)*step, step


def draw(stations, summary, cfg, path):
    layouts=list(dict.fromkeys(r["layout"] for r in stations))
    height = 205+143*len(layouts)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="{height}" viewBox="0 0 1060 {height}" role="img" aria-labelledby="title desc">',
         '<title id="title">路线误差与校准结果</title><desc id="desc">左侧为无噪声累计误差，右侧为重复试次的误差区间。完整数据见 summary.csv 与 stations.csv。</desc>',
         f'<rect width="1060" height="{height}" fill="#fbf9f3"/>',
         '<g font-family="Noto Sans CJK SC, sans-serif">']
    def label(x,y,s,size=14,color=INK,anchor="start",weight=400):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>')
    def line(x1,y1,x2,y2,color,width=1,dash=""):
        svg.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
    label(36,48,"双桩视距台",33,weight=700)
    cs = cfg["slope_mm_per_m"]
    knots = cfg["calibration_stations"]
    delta = (cs[-1]-cs[0])/(len(cs)-1)
    linear = all(abs(c-cs[0]-i*delta) < 1e-10 for i,c in enumerate(cs))
    shape = "线性" if linear else "非线性"
    anchors = "、".join(map(str, knots)) if len(knots) <= 8 else f"{knots[0]} 至 {knots[-1]}，共 {len(knots)} 处"
    label(37,77,f"{len(cs)} 站模拟 · 首末斜率 {cs[0]:+.3f} 至 {cs[-1]:+.3f} mm/m（{shape}） · 校准站 {anchors} · 端点偏高为正",15)
    line(36,95,1024,95,INK,1.5)
    label(36,123,"逐站累计误差",19,weight=650)
    label(36,148,"无噪声原始读数 · 单位 mm",13)
    label(550,123,"终点误差分布",19,weight=650)
    label(550,148,"点为试次均值，横线为中央 95% 区间 · 单位 mm",13)
    a,b,dy=extent([r["raw_cum_error_mm"] for r in stations])
    left,right,dx=extent([r[key] for r in summary for key in ("p025_mm","p975_mm")])
    X=lambda v: 660+355*(v-left)/(right-left)
    for j,name in enumerate(layouts):
        y=175+143*j
        label(36,y+18,NAMES.get(name,name),16,weight=650)
        rows=[r for r in stations if r["layout"]==name]
        Y=lambda v: y+95-82*(v-a)/(b-a)
        values=[0.]+[r["raw_cum_error_mm"] for r in rows]
        xx=lambda i:146+338*i/len(rows)
        for k in range(round((b-a)/dy)+1):
            v=a+k*dy
            line(146,Y(v),484,Y(v),"#9aa9a8" if v==0 else "#dcded7",1)
            label(134,Y(v)+4,f"{v:g}",11,anchor="end")
        pts=" ".join(f"{xx(i):.2f},{Y(v):.2f}" for i,v in enumerate(values))
        svg.append(f'<polyline points="{pts}" fill="none" stroke="{ACCENT}" stroke-width="2.8"/>')
        for i,v in enumerate(values):
            svg.append(f'<circle cx="{xx(i):.2f}" cy="{Y(v):.2f}" r="3" fill="{ACCENT}"/>')
            if len(rows)<=12 or i in (0,len(rows)):
                label(xx(i),y+114,str(i),11,anchor="middle")
        label(484,y+132,"站次",11,anchor="end")
        for k in range(round((right-left)/dx)+1):
            v=left+k*dx
            line(X(v),y+9,X(v),y+95,"#89a09d" if v==0 else "#dfdfd8",1)
            label(X(v),y+114,f"{v:g}",11,anchor="middle")
        for k,r in enumerate(r for r in summary if r["layout"]==name):
            yy=y+22+k*30
            label(550,yy+5,MODES[r["mode"]],14)
            l,u=X(r["p025_mm"]),X(r["p975_mm"])
            line(l,yy,u,yy,RUST,2)
            for xx2 in (l,u): line(xx2,yy-4,xx2,yy+4,RUST,1.6)
            svg.append(f'<circle cx="{X(r["mean_mm"]):.2f}" cy="{yy}" r="4.2" fill="{RUST}"/>')
        if j<len(layouts)-1: line(36,y+137,1024,y+137,"#d6d9d2")
    svg.append("</g></svg>")
    path.write_text("\n".join(svg)+"\n",encoding="utf-8")
