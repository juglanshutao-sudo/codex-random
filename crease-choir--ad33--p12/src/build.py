"""Build local ink atlas, state catalogue and a two-page duplex PDF."""
import html
import itertools
import json
import os
from pathlib import Path
import shutil
import textwrap

import fitz
from playwright.sync_api import sync_playwright
from atlas import land, zone, path, route_joins

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
REACHES = json.loads((SRC / "voices.json").read_text())
PAPER = "#f4edda"
INK = "#243c34"
RED = "#943e27"
BANK = land()
SLOT_TOP = 149
HINGE = 223


def write(name, value):
    (ROOT/name).write_text(value,encoding="utf-8")


def tx(x,y,content,size=3.4,color=INK,bold=False):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}">{html.escape(content)}</text>')


def map_layers(bits=None):
    layers=[BANK]
    for i in range(3):
        for b in (0,1):
            if bits and int(bits[i])!=b: continue
            if bits:
                layers.append(zone(i,b))
            else:
                layers.append(f'<g id="zone-{i}-{b}">'+zone(i,b)+'</g>')
    layers.append(route_joins())
    return "".join(layers)


def state_catalogue():
    table=[]
    for bits in map("".join,itertools.product("01",repeat=3)):
        choices=[r["choices"][int(b)] for r,b in zip(REACHES,bits)]
        table.append({"state":bits,"places":[q["place"] for q in choices],
                      "features":[q["feature"] for q in choices],
                      "route":"".join(q["line"] for q in choices)})
    write("truth.json",json.dumps(table,ensure_ascii=False,indent=2)+"\n")
    items="".join(f'<li><a href="index.html#{r["state"]}">{r["state"]}　{" › ".join(r["places"])}</a><p>{r["route"]}</p></li>' for r in table)
    write("readings.html",f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>八条归途</title><style>body{{background:#f4edda;color:#243c34;max-width:840px;margin:36px auto;padding:0 18px;font:17px/1.7 "Noto Serif CJK SC",serif}}a{{color:#79371f}}ul{{padding:0;list-style:none}}li{{border-top:1px solid #a8a997;padding:12px 0}}p{{margin:.35em 0}}</style><a href="index.html">← 回到摊页</a><h1>八条归途</h1><p>三位从左到右对应起步、过河、归家。0 为合门，1 为开门。选择一条即可读图。</p><ul>{items}</ul></html>')


def cross(x,y):
    return path(f"M{x-2},{y}h4m-2,-2v4",stroke=INK,width=.25)


def frame(content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" '
            f'font-family="Noto Serif CJK SC, serif">{content}</svg>')


def gauge(x,y,reading=0):
    # Keep the seven marks and pointer outside the 2 mm cut uncertainty.
    color="#37546b"
    lines=[]
    for tick in range(-3,4):
        length=3.1 if tick==0 else 1.8
        lines.append(path(f"M{x-2.8},{y+tick}h-{length}",stroke=color,width=.26))
    lines.append(path(f"M{x+2.8},{y+reading}l2.3,-.8v1.6Z",
                      fill=color,stroke=color,width=.17))
    return "".join(lines)


def panels(bit):
    bits=str(bit)*3
    out=[f'<rect x="0" y="{SLOT_TOP}" width="210" height="74" fill="{PAPER}"/>']
    out.append(f'<svg x="0" y="170" width="210" height="37" viewBox="0 0 900 230" preserveAspectRatio="none">{map_layers(bits)}</svg>')
    for i,r in enumerate(REACHES):
        q=r["choices"][bit]
        x=i*70+6
        out += [tx(x,156.5,r["reach"]+"  /  "+["勘测记录","渔人口述"][bit],2.9,RED),tx(x,166.8,q["place"],7,bold=True)]
        for k,line in enumerate(q["line"].replace("，","，|",1).split("|")):
            out.append(tx(x,213.5+4.6*k,line,3.35))
    out.extend(gauge(x,165) for x in (70,140))
    return "".join(out)


def plates():
    marks="".join(cross(x,y) for x in (9,201) for y in (9,145))
    front=[f'<rect width="210" height="297" fill="{PAPER}"/>',marks,
           tx(16,13,"旧河道口述图册　／　折读本",3.7),
           tx(15,39,"河名折三次",17,bold=True),
           tx(16,51,"勘测员记得，过河那天桥上有三块新板。",5.6),
           tx(16,61,"渔人记得，收篙的时候，船底正好响了三声。",4.5),
           path("M15,69h180",width=.4),
           tx(16,79,"做成一张可以改口的地图",5.2,bold=True),
           tx(16,89,"① A4 纵向、原尺寸 100%、双面长边翻转。对光看两面十字，误差以 2 mm 为限。",3.55),
           tx(16,97,"② 正面朝上，从底边沿两条实线各剪 74 mm，到虚线即停。页边留白处也要剪开。",3.55),
           tx(16,105,"③ 将三扇纸门沿虚线朝上折平，遮住下图。由左至右读地名、红色路线和路线句。",3.55),
           tx(16,113,"④ 任选一门向下翻平，勘测记录就让位给渔人口述。随时合起，可独立改回。",3.55),
           tx(16,119,"缝边三角对读左侧七条刻线，每格 1 mm。超出三格时，依页背图例重查折线。",3.15,RED),
           path("M16,124h50m-50,-2v4m50,-4v4",width=.4),tx(70,125,"打印校尺　50 mm",3.2),
           tx(16,139,"归家图　　南岸出发　→　北岸归家",5.5,bold=True),
           tx(130,138,"红虚线循路，朱色接头跨缝。",3.6,RED),panels(1)]
    for i,r in enumerate(REACHES):
        x=6+i*70
        q=r["choices"][1]
        front += [tx(x,235,"渔人说",3.5,RED),tx(x,249,q["place"],7,bold=True)]
        for j,line in enumerate(textwrap.wrap(q["quote"],15)):
            front.append(tx(x,260+j*6,line,3.7))
        front.append(tx(x,282,"向上合门　↑",3.6,RED))
    front+=[path("M5,223H205",width=.32,extra='stroke-dasharray="2 1.3"')]+[path(f"M{x},297V223",width=.45) for x in (70,140)]
    back=[f'<rect width="210" height="297" fill="{PAPER}"/>',marks,tx(16,21,"勘测簿的背面",8,bold=True),
          tx(16,37,"编图人按起步、过河、归家三段誊清如下。",4.1)]
    for i,r in enumerate(REACHES):
        q=r["choices"][0]
        y=57+i*39
        back += [tx(16,y,r["reach"]+"　／　"+q["place"],6,bold=True),tx(16,y+11,q["quote"],4)]
    back += [tx(16,157,"接缝试读",5.3,bold=True),
             '<g transform="translate(37 171) scale(1.7)">'+gauge(0,0,2)+'</g>',
             tx(56,167,"左侧长刻是零位。右侧三角低两格，此处相差 2 mm。",3.35),
             tx(56,175,"两处各读一次。超过三格时先重压折线，再查对光十字。",3.35),
             tx(56,183,"遇到接缝，沿朱色埠头从一侧走到另一侧。",3.35),
             tx(16,191,"制册记",5.3,bold=True),tx(16,201,"河道、人物与口述均为虚构。两种称呼只在纸门上相遇。",4),
             tx(16,211,"本面页底为合门后的图版，朝向随折纸而转正。",3.6,RED),
             f'<g transform="translate(210 446) rotate(180)">{panels(0)}</g>']
    # Marks painted last so paired targets survive the panel backgrounds.
    return frame("".join(front)+marks),frame("".join(back)+marks)


def main():
    atlas='<svg class="map" viewBox="0 0 900 230" role="img" aria-label="旧河道地图，红虚线从南岸出发，经中段过河，抵北岸家门">'+map_layers()+'</svg>'
    write("index.html",(SRC/"spread.html").read_text().replace("__ATLAS__",atlas).replace("__DATA__",json.dumps(REACHES,ensure_ascii=False)))
    state_catalogue()
    front,back=plates()
    content='<meta charset="utf-8"><style>@page{size:A4;margin:0}*{margin:0}svg{display:block}section{break-after:page}</style><section>'+front+'</section><section>'+back+'</section>'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
        page=browser.new_page()
        page.set_content(content)
        page.evaluate("document.fonts.ready")
        data=page.pdf(prefer_css_page_size=True,print_background=True)
        browser.close()
    # Chromium rounds CSS sheet size to a printer pixel. Use exact metric page boxes.
    with fitz.open(stream=data,filetype="pdf") as chrome,fitz.open() as pdf:
        assert len(chrome)==2, len(chrome)
        for i in range(2):
            page=pdf.new_page(width=210*72/25.4,height=297*72/25.4)
            page.show_pdf_page(page.rect,chrome,i,keep_proportion=False)
        pdf.set_metadata({"title":"河名折三次","author":"旧河道口述图册","subject":"A4 长边双面折读本"})
        pdf.save(ROOT/"river-book.pdf",garbage=4,deflate=True)


if __name__=="__main__":
    main()
