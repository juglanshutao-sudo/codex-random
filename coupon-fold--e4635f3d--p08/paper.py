"""Dimensioned, local exports. All geometry is held in millimetres."""
import csv
import html
import json
import math
from pathlib import Path
import shutil
import tempfile
from xml.sax.saxutils import escape

TEAL = "#006b63"
ORANGE = "#ae4c1e"
INK = "#172c35"

def num(v):
    return f"{v:.10f}".rstrip("0").rstrip(".") or "0"


def flat_svg(part, digest):
    length,width = part["length"],part["width"]
    # Position labels outside the blank. Neighbouring notes use a new lane
    # when their bounding estimates overlap; every leader stays at its bend X.
    lanes=[]
    notes=[]
    left,right=0.0,length
    for bend in part["bends"]:
        x=bend["x"]
        arrow="↑" if bend["turn"]>0 else "↓"
        msg=f'{bend["id"]} {arrow} {x:.3f} mm'
        half=len(msg)*1.24+1
        center=min(max(x,half),max(half,length-half))
        lo,hi=center-half,center+half
        lane=next((i for i,end in enumerate(lanes) if end+2<lo),len(lanes))
        if lane==len(lanes):
            lanes.append(hi)
        else:
            lanes[lane]=hi
        notes.append((x,center,width+7+lane*6,msg))
        left=min(left,lo)
        right=max(right,hi)
    pad=2.0
    w=right-left+2*pad
    h=width+10+max(0,len(lanes)-1)*6+pad
    head=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{num(w)}mm" '
          f'height="{num(h)}mm" viewBox="{num(left-pad)} -2 {num(w)} {num(h)}">')
    lines=[head,f'<title>{escape(part["name"])} | 1:1 mm | {digest}</title>',
           '<desc>Datum: left cut edge x=0. CUT is the outline. BEND lines are neutral arc midpoints.</desc>',
           f'<g id="CUT" fill="none" stroke="{INK}" stroke-width="0.18"><rect x="0" y="0" width="{num(length)}" height="{num(width)}"/></g>']
    for direction,color,dash in (("UP",TEAL,"3 1"),("DOWN",ORANGE,"3 1 0.5 1")):
        lines.append(f'<g id="BEND_{direction}" stroke="{color}" stroke-width="0.15" stroke-dasharray="{dash}">')
        for b in part["bends"]:
            if b["direction"]==direction:
                x=num(b["x"])
                lines.append(f'<line id="{b["id"]}" x1="{x}" x2="{x}" y1="0" y2="{num(width)}"><title>{b["id"]} {direction} {num(b["turn"])}°</title></line>')
        lines.append("</g>")
    lines.append(f'<g id="INSPECTION_NOTES" fill="{INK}" font-family="sans-serif" font-size="3.7" text-anchor="middle">')
    for x,center,y,msg in notes:
        lines.append(f'<path d="M {num(x)} {num(width)} V {num(y-4.4)} H {num(center)}" fill="none" stroke="#52646d" stroke-width=".18"/>')
        lines.append(f'<text x="{num(center)}" y="{num(y)}">{escape(msg)}</text>')
    lines.append("</g>")
    return "\n".join(lines+["</svg>"])


def section_svg(p):
    # Build centre-of-thickness section from true tangent segments. Sweep in
    # y-down SVG coordinates, positive turn is counter-clockwise in the section.
    t=float(p["source_plan"]["t"])*(25.4 if p["unit"]=="in" else 1)
    x=y=a=0.0
    path=["M 0 0"]
    xs,ys=[x],[y]
    labels=[]
    for i,s in enumerate(p["straights"]):
        x+=s*math.cos(a)
        y-=s*math.sin(a)
        path.append(f"L {num(x)} {num(y)}")
        xs.append(x); ys.append(y)
        if i<len(p["bends"]):
            b=p["bends"][i]
            q=math.radians(b["turn"])
            sign=1 if q>0 else -1
            r=b["r"]+t/2
            cx=x-sign*r*math.sin(a)
            cy=y-sign*r*math.cos(a)
            for j in range(1,33):
                theta=a+q*j/32
                px=cx+sign*r*math.sin(theta)
                py=cy+sign*r*math.cos(theta)
                xs.append(px); ys.append(py)
                if j==16:
                    labels.append((px,py,b))
            x,y=xs[-1],ys[-1]
            path.append(f"A {num(r)} {num(r)} 0 0 {0 if q>0 else 1} {num(x)} {num(y)}")
            a+=q
    span=max(max(xs)-min(xs),max(ys)-min(ys),t,1)
    size=span*0.075
    pad=size*2.6+t/2
    box=(min(xs)-pad,min(ys)-pad,max(xs)-min(xs)+2*pad,max(ys)-min(ys)+2*pad)
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(num(v) for v in box)}">',
           f'<title>{escape(p["name"])} · formed section</title>',
           f'<path d="{" ".join(path)}" fill="none" stroke="{INK}" stroke-width="{num(t)}" />']
    for px,py,b in labels:
        color=TEAL if b["direction"]=="UP" else ORANGE
        lines.append(f'<circle cx="{num(px)}" cy="{num(py)}" r="{num(size*.24)}" fill="{color}"/>')
        lines.append(f'<text x="{num(px+size*.5)}" y="{num(py-size*.45)}" font-size="{num(size)}" fill="{color}" style="font-family:sans-serif;font-weight:bold;paint-order:stroke;stroke:white;stroke-width:{num(size*.10)}">{b["id"]}</text>')
    return "\n".join(lines+["</svg>"])


def report(p,lock,data):
    e=lambda x:html.escape(str(x))
    unit=p["unit"]
    sc=25.4 if unit=="in" else 1
    fmt=lambda x:f"{x/sc:.{5 if sc>1 else 3}f}"
    g=lock["body"]["config"]
    stamp=lock["sha256"][:12]
    bendrows=[]
    for b in p["bends"]:
        vals=[b["id"],b["group"],f'{b["turn"]:+g}°',fmt(b["setback"]),fmt(b["ba"]),fmt(b["bd"]),fmt(b["start"]),fmt(b["x"]),fmt(b["end"])]
        bendrows.append("<tr>"+"".join(f"<td>{e(v)}</td>" for v in vals)+"</tr>")
    legs="".join(f'<tr><td>L{i}</td><td>{fmt(d)}</td><td>{fmt(f)}</td></tr>' for i,(d,f) in enumerate(zip(p["legs"],p["straights"]),1))
    samples=[]
    for name,group in data["groups"].items():
        c=group["condition"]
        samples.append(f'<h3>{e(name)}</h3><p>{e(" / ".join(c[k] for k in ("material","tool","grain","face")))} · t {fmt(c["t"])} / R {fmt(c["r"])} {unit} · 回转 {c["turn"]:g}°</p>')
        samples.append(f'<p>{group["n"]} 块纳入 · BD 均值 {fmt(group["bd"])} {unit} · s {fmt(group["sd"])} · K {group["k"]:.5f} ± {group["u_k"]:.5f} (1u) · 留一 RMSE {fmt(group["loo_rmse"])} {unit}</p>')
        samples.append('<div class="scroll"><table><tr><th>试片</th><th>A</th><th>B</th><th>原坯</th><th>BD</th><th>K</th><th>留一误差</th><th>复核</th></tr>')
        for s in group["samples"]:
            vals=[s["id"],fmt(s["A"]),fmt(s["B"]),fmt(s["blank"]),fmt(s["bd"]),f'{s["k"]:.5f}',fmt(s["loo"]) if "loo" in s else "—"," ".join(filter(None,[("剔除 "+s["exclude"]) if s["exclude"] else "纳入",*s["flags"],s["review"]]))]
            samples.append("<tr>"+"".join(f"<td>{e(v)}</td>" for v in vals)+"</tr>")
        samples.append("</table></div>")
    missed="、".join(e(s["id"]) for s in data["orphans"]) or "无"
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(p["name"])} · 下料复核单</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#f1f0e9;color:{INK};font:15px/1.6 system-ui,sans-serif}}main{{max-width:990px;margin:auto;padding:32px clamp(16px,5vw,64px) 72px;background:#fffefa}}header{{border-top:5px solid {INK};padding-top:16px}}.meta{{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:#405761;font:13px/1.5 monospace}}h1{{font-size:clamp(28px,5vw,52px);line-height:1.15;letter-spacing:-.035em;margin:24px 0 12px}}h2{{font-size:23px;border-bottom:1px solid #b5c1bd;margin:36px 0 12px}}h3{{font-size:17px;margin:22px 0 0}}p{{margin:.45em 0}}.metric{{color:{TEAL};font-variant-numeric:tabular-nums;font-size:clamp(26px,5vw,42px);line-height:1.2;font-weight:700;margin:.5em 0}}.figs{{display:grid;grid-template-columns:1fr 1.25fr;gap:16px}}figure{{margin:10px 0 0;border:1px solid #c5ceca;padding:14px;min-width:0}}figcaption{{color:#425762;font-size:13px}}img{{display:block;width:100%;height:150px;object-fit:contain;margin:8px 0}}.scroll{{overflow-x:auto}}table{{width:100%;border-collapse:collapse;font:14px/1.5 ui-monospace,monospace;white-space:nowrap}}th,td{{padding:7px 8px;text-align:right;border-bottom:1px solid #d7ded9}}th{{color:#415862;background:#eff3ee}}td:first-child,th:first-child{{text-align:left}}a{{color:{TEAL}}}footer{{margin-top:28px;color:#455b65;font-size:13px}}@media(max-width:600px){{.figs{{grid-template-columns:1fr}}img{{height:150px}}}}@media print{{body,main{{background:white}}main{{padding:0}}.scroll{{overflow:visible}}th,td{{padding:4px;font-size:10px}}tr,figure{{break-inside:avoid}}}}</style><main>
<header><div class="meta"><span>折弯试片账 / COUPON FOLD</span><span>工况快照 {stamp}</span></div><h1>{e(p["name"])}</h1><p>{'合成验算' if g["source"]=="synthetic" else '用户实测试片'} · {e(g["basis"])}</p><p class="metric">{fmt(p["length"])} × {fmt(p["width"])} {unit}</p><p>展开长 × 条宽，从左切边 X = 0 起量。预测下一件展开长的标准不确定度 {fmt(p["u_next"])} {unit}。工况均值贡献 {fmt(p["u_mean"])} {unit}。</p></header>
<div class="figs"><figure><figcaption>成形截面 · 从左端沿板带追踪</figcaption><img alt="成形截面与折弯编号" src="section.svg"></figure><figure><figcaption>展开预览 · 折号 / 折向 / 距左切边 X（mm）</figcaption><img alt="空白板带轮廓与折线" src="flat.svg"><a href="flat.svg">打开 1∶1 毫米 SVG</a></figure></div>
<h2>折线定位</h2><p>所有表格长度均为 {unit}。起点和终点界定中性弧展开区域，中心为其几何中点。转角按截面左端向右端的行进方向记正负。正折弯内面 {e(p["inside_faces"].get("positive","未使用"))}，负折弯内面 {e(p["inside_faces"].get("negative","未使用"))}。</p>
<div class="scroll"><table><tr><th>折号</th><th>工况</th><th>回转</th><th>外退距</th><th>BA</th><th>BD</th><th>X 起点</th><th>X 中心</th><th>X 终点</th></tr>{"".join(bendrows)}</table></div>
<h2>切点复算</h2><table><tr><th>段</th><th>外虚交长</th><th>切点间直长</th></tr>{legs}</table><p>中性弧总长 {fmt(sum(b["ba"] for b in p["bends"]))} + 直长合计 {fmt(sum(p["straights"]))} = {fmt(p["length"])} {unit}。</p>
<h2>试片溯源</h2>{"".join(samples)}<p>隔离的未匹配试片：{missed}。</p><footer>尺寸表使用工况实测扣除的均值。预测含重复试片散布与录入的标准测量不确定度，目标外尺寸按给定值处理。SVG 的 CUT 为切边，BEND_UP 和 BEND_DOWN 为标记层，INSPECTION_NOTES 为独立复核标注层。弯曲中心与实际机床挡料位置需分别核对。<br><a href="firstoff-template.json">首件实测记录空表</a> · <a href="bends.csv">折线表 CSV</a> · <a href="plan.json">目标截面</a> · <a href="calibration.lock.json">可重开工况</a></footer></main></html>'''


def export_packet(output,part,lock,data,job):
    firstoff = dict(schema="coupon-fold/firstoff/1",job=job,part_id=None,source=None,
                    basis=None,unit=part["unit"],
                    actual=dict(material=None,grain=None,t=None,blank=None,
                                legs=[None]*len(part["legs"]),
                                bends=[dict(tool=None,face=None,r=None,turn=None) for _ in part["bends"]]),
                    tolerances=dict(leg=None,blank=None,t=None,r=None,turn=None))
    if output.exists():
        raise FileExistsError(f"{output} 已存在，请指定新的尺寸包目录")
    tmp=Path(tempfile.mkdtemp(dir=output.parent,prefix=".coupon-fold-"))
    try:
        for name,content in [
            ("firstoff-template.json",json.dumps(firstoff,ensure_ascii=False,indent=2)+"\n"),
            ("flat.svg",flat_svg(part,lock["sha256"])),
            ("section.svg",section_svg(part)),
            ("sheet.html",report(part,lock,data)),
            ("plan.json",json.dumps(part["source_plan"],ensure_ascii=False,indent=2)+"\n"),
            ("calibration.lock.json",json.dumps(lock,ensure_ascii=False,sort_keys=True,indent=2)+"\n"),
            ("result.json",json.dumps(dict(part,geometry_unit="mm",snapshot=lock["sha256"]),ensure_ascii=False,indent=2)+"\n")]:
            (tmp/name).write_text(content,encoding="utf-8")
        with (tmp/"bends.csv").open("w",encoding="utf-8",newline="") as f:
            writer=csv.writer(f)
            writer.writerow("id,group,turn_deg,direction,BA_mm,BD_mm,K,x_start_mm,x_center_mm,x_end_mm".split(","))
            for b in part["bends"]:
                writer.writerow([b[k] if isinstance(b[k],str) else num(b[k]) for k in
                                 ("id","group","turn","direction","ba","bd","k","start","x","end")])
        tmp.rename(output)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
