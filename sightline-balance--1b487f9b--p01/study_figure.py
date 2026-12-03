"""Draw the two controlled V3 experiments on their native measurement scales."""
from html import escape
from math import ceil, floor, log10

TEAL = "#116c6b"
RUST = "#ab5032"
BLUE = "#405b84"
INK = "#172e39"
GRID = "#d6dbd6"


def draw_study(geometry, coverage, path):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="510" viewBox="0 0 1100 510" role="img" aria-labelledby="title desc">',
           '<title id="title">双桩几何与校准站覆盖</title><desc id="desc">左图绘出距差减小时的路线端点标准差，右图分解四种校准方案的方向差和漂移残差。</desc>',
           '<rect width="1100" height="510" fill="#fbf9f3"/><g font-family="Noto Sans CJK SC, sans-serif">']
    def txt(x,y,t,sz=14,color=INK,anchor="start",bold=400):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" fill="{color}" text-anchor="{anchor}" font-weight="{bold}">{escape(str(t))}</text>')
    def line(x1,y1,x2,y2,c,w=1):
        svg.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{w}"/>')
    def rect(x,y,w,h,c):
        svg.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{c}"/>')
    def dot(x,y,c):
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.3" fill="#fbf9f3" stroke="{c}" stroke-width="1.5"/>')
    txt(38,48,"双桩校准的两个限制",32,bold=700)
    seed, trials, sigma = (geometry[0][key] for key in ("seed","trials","read_sd_mm"))
    txt(39,78,f"六站同向偏置 · 每站距差 +20 m · 左图每组 {trials} 次共用噪声，σ = {sigma:g} mm，种子 {seed}",15)
    line(38,98,1062,98,INK,1.5)
    txt(38,133,"双桩距差越小，校正越不稳定",20,bold=650)
    txt(38,158,"线为解析标准差，空心圆为模拟样本标准差 · 双对数坐标",13)
    txt(581,133,"内部校准捕捉了多少偏差？",20,bold=650)
    txt(581,158,"共同斜率仅第 2—5 站为 +0.1 mm/m，方向差各站 +0.02 mm/m",13)
    selected=[r for r in geometry if r["status"]=="estimable"]
    positive_sd=[r[k] for r in selected for k in ("sample_sd_mm","predicted_sd_mm") if r[k]>0]
    low=floor(log10(min(positive_sd)))
    high=max(low+1,ceil(log10(max(positive_sd))))
    def x(value): return 102+396*(log10(value)+2)/log10(3000)
    def y(value): return 380-178*(log10(value)-low)/(high-low)
    for p in range(low,high+1):
        v=10**p
        if high-low>9 and (p-low)%ceil((high-low)/9): continue
        line(102,y(v),498,y(v),GRID)
        txt(92,y(v)+4,f"{v:g}",12,anchor="end")
    for v in (.01,.1,1,10,30):
        line(x(v),202,x(v),381,GRID)
        txt(x(v),400,f"{v:g}",12,anchor="middle")
    txt(38,188,"终点标准差（mm）",13)
    txt(498,425,"两次设站距差之差 |Δq|（m）",13,anchor="end")
    for mode,col,legend,pos in (("raw",BLUE,"原始",45),("first",RUST,"首个双桩",162),("interpolated",TEAL,"双桩插值",319)):
        rows=sorted((r for r in selected if r["mode"]==mode),key=lambda r:r["delta_q_m"])
        points=" ".join(f'{x(r["delta_q_m"]):.2f},{y(r["predicted_sd_mm"]):.2f}' for r in rows)
        svg.append(f'<polyline points="{points}" stroke="{col}" fill="none" stroke-width="2"/>')
        for r in rows:
            if r["sample_sd_mm"]>0:
                dot(x(r["delta_q_m"]),y(r["sample_sd_mm"]),col)
        line(pos,452,pos+22,452,col,2); dot(pos+11,452,col); txt(pos+30,457,legend,14)
    bars=[r for r in coverage if r["layout"]=="offset" and r["gap_mm_per_m"]>0]
    bx=714
    scale=26
    for tick in (0,2,4,6,8,10):
        xx=bx+scale*tick
        line(xx,202,xx,381,GRID)
        txt(xx,400,str(tick),12,anchor="middle")
    txt(581,188,"校准站号",13)
    for i,r in enumerate(bars):
        yy=221+43*i
        txt(701,yy+4,r["anchors"].replace("|","、"),13,anchor="end")
        dw=max(0.,r["drift_bias_mm"])*scale
        gw=r["direction_bias_mm"]*scale
        rect(bx,yy-7,dw,14,TEAL); rect(bx+dw,yy-7,gw,14,RUST)
        txt(bx+dw+gw+9,yy+5,f'+{r["reconstructed_mm"]:.1f}',14)
    txt(1030,425,"无噪声插值后的终点偏差（mm）",13,anchor="end")
    for pos,col,legend in ((608,TEAL,"未捕捉的共同斜率"),(844,RUST,"同站方向差")):
        rect(pos,446,20,12,col); txt(pos+27,457,legend,14)
    line(38,474,1062,474,GRID)
    txt(38,498,"|Δq| = 0 时无法估计斜率。各试次的读数独立同方差，仪器方向差保持给定值。",13)
    svg.append('</g></svg>')
    path.write_text("\n".join(svg)+"\n",encoding="utf-8")
