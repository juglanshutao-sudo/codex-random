"""Regenerate the local reader, original six intuitively ordered leaves and print PDF."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from illustrate import *

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'editions'
OUT.mkdir(exist_ok=True)
def scene(i):
    return ''.join(f'<g transform="translate(0 {b*225})">'+band(b,i)+'</g>' for b in range(3))
def registration():
    # Page mm; trimmed upper left (7.5,75); lower right (202.5,210).
    s=''
    for x,Y,dx,dy in [(7.5,75,-1,-1),(202.5,75,1,-1),(7.5,210,-1,1),(202.5,210,1,1)]:
        s+=line(x+dx,Y,x+5*dx,Y,INK,.25)+line(x,Y+dy,x,Y+5*dy,INK,.25)
    return s
def sheet(body):
    return svg(body,'210mm','297mm','0 0 210 297')
def topnum(small,title):
    return txt(14,20,small,3,INK,SANS)+line(14,25,196,25,INK,.35)+txt(14,44,title,8)
def ruler():
    return line(35,246,135,246,INK,.25)+line(35,243,35,249,INK,.3)+line(135,243,135,249,INK,.3)+txt(35,256,'两端刻线中心距 100 mm　·　原寸 / 100%　·　关闭适应纸张',3,INK,SANS)
def bookleaf(i):
    s=topnum('AFTER THE SHUTTERS　/　夜街翻页书','母页 0'+str(i+1)+'　'+LEAVES[i][0])
    s+=registration()+rect(7.5,75,15,135,'#e5ddc7')
    s+='<g transform="translate(22.5 75) scale(.2)">'+scene(i)+'</g>'
    for y in (120,165):s+=line(22.5,y,204,y,'#453d34',.25)+circ(22.5,y,.55,PAPER,INK,.25)
    s+=line(22.5,75,22.5,210,'#625746',.22).replace('/>',' stroke-dasharray="1.2,1.0"/>')
    for y in (97.5,142.5,187.5):
        s+=line(15,y-6,15,y+6,INK,.28)+line(14,y-6,16,y-6,INK,.28)+line(14,y+6,16,y+6,INK,.28)
    s+=txt(14,224,'只剪两条横线。自右往左剪到小圆点；左侧 15 mm 留作订根。',3.6,INK,SANS)+ruler()
    return sheet(s)
def cover():
    s=topnum('AFTER THE SHUTTERS　/　夜街翻页书','封面　整张保留')
    s+=registration()+rect(7.5,75,195,135,INK)+rect(7.5,75,15,135,DARK)
    for y in (97.5,142.5,187.5):s+=line(15,y-6,15,y+6,PALE,.3)
    s+=txt(34,98,'A F T E R   T H E   S H U T T E R S',4,OCHRE,SANS)+txt(34,126,'打烊后，',15,PAPER)+txt(34,148,'街还开着',15,PAPER)
    for i in range(6):
        x=35+i*22;s+=rect(x,169,16,15,TONES[i])+rect(x+2,171,12,11,[OCHRE,PALE,PEACH][i%3])+line(x+8,171,x+8,182,INK,.6)
    s+=txt(35,198,'六叶可拆读的夜街　　屋上 ／ 柜台 ／ 路面',3.5,PAPER,SANS)
    s+=txt(14,225,'沿四角裁记裁成 195 × 135 mm。封面不剪横缝，只在左订根压折。',3.5,INK,SANS)+ruler()
    return sheet(s)
def guide():
    s=topnum('AFTER THE SHUTTERS　/　制作台','制作这条夜街')
    lines=[
        ('01　原寸单面打印', 'A4 纵向，8 页，关闭双面和缩放。用尺量本页的 100 mm 校准线。'),
        ('02　先裁成同一开本', '第 2 页是封面，第 3–8 页是母页。沿四角外裁记裁成 195 × 135 mm。'),
        ('03　从书口剪两刀', '仅母页：距书头 45 / 90 mm 各剪一条横线，自右缘剪到小圆点即停。'),
        ('04　压折后叠放', '距左边 15 mm 的竖虚线处轻压折痕；封面同处压折。封面在上，'),
        ('', '下方按 01 灯油、02 修表、03 缝衣、04 面包、05 照相、06 花铺排好，正面向上。'),
        ('05　侧订三枚', '订线距左边 7.5 mm。上中下三条中心各订一枚，钉冠顺书脊方向，'),
        ('', '或在每对短刻线末端打两孔，各用一段线在背面打结；勿缝到画面。'),
        ('06　翻读', '打开封面，沿折线向左掀一条书页，另两条留在右边。按屋上、柜台、路面顺读。'),
    ]
    y=60
    for heading,detail in lines:
        if heading:s+=txt(14,y,heading,4.4,INK,SANS);y+=8
        s+=txt(14,y,detail,3.35,INK,SANS);y+=12
    # A dimensioned overview has the same 13:9 ratio as the paper book.
    x,y=146,207
    s+=rect(x,y,39,27,'none',f'stroke="{INK}" stroke-width=".3"')+rect(x,y,3,27,PALE)
    for Y in (y+9,y+18):s+=line(x+3,Y,x+39,Y,INK,.3)
    for Y in (y+4.5,y+13.5,y+22.5):s+=line(x+1.5,Y-1,x+1.5,Y+1,INK,.3)
    s+=txt(14,216,'成品 195 × 135 mm；每道页条高 45 mm。',3.6)+txt(14,227,'订根 15 mm　｜　两条横缝各长 180 mm',3.6)+ruler()
    return sheet(s)

def generate_reader():
    tm='';ps=''
    for b,label in enumerate(('屋上','柜台','路面')):
        ps+=f'<div class="picker"><div><small></small><strong></strong></div><div class="controls"><button aria-label="{label}上一叶">←</button><button aria-label="{label}下一叶">→</button></div></div>'
        for i in range(6):
            tm+=f'<template id="s{b}{i}">'+svg(band(b,i))+'</template>'
    reader=(ROOT/'src/reader.html').read_text().replace('%%DATA%%',json.dumps(LEAVES,ensure_ascii=False)).replace('%%TEMPLATES%%',tm).replace('%%PICKERS%%',ps)
    (ROOT/'index.html').write_text(reader)

def generate():
    generate_reader()
    docs=[guide(),cover()]+[bookleaf(i) for i in range(6)]
    html='<!doctype html><meta charset="utf-8"><title>打烊后，街还开着</title><style>@page{size:A4 portrait;margin:0}*{box-sizing:border-box}body{margin:0}section{width:210mm;height:297mm;break-after:page;overflow:hidden}section:last-child{break-after:auto}svg{display:block}</style>'+''.join('<section>'+d+'</section>' for d in docs)
    (OUT/'masters.html').write_text(html)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        page=browser.new_page();page.set_content(html);page.evaluate('document.fonts.ready');page.pdf(path=OUT/'night-street.pdf',prefer_css_page_size=True,print_background=True);browser.close()
if __name__=='__main__':generate()
