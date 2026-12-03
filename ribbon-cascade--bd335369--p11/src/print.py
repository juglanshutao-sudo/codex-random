"""Generate self-contained printable A4 HTML and vector PDF with Chromium."""
from pathlib import Path
from html import escape
from shutil import which
from playwright.sync_api import sync_playwright
from art import BASE, NAMES, HANDS, make
import json, subprocess
make()
frames=json.loads(subprocess.check_output(['node',str(BASE/'src/verify-model.js')]))['frames']
def page(n,title,body):
    return f'<section><header><b>沿窗落下的蓝手套</b><span>RIBBON CASCADE　·　{n:02d} / 06</span></header><h1>{title}</h1>{body}</section>'
def svg(fid):
    return (BASE/'art'/f'{fid}.svg').read_text()
def circ(x,y,r,c):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
pages=[]
for sh in range(3):
    cards=''
    for i in range(2*sh,2*sh+2):
        for f in 'AB':
            key=f'{i+1}{f}';top='N' if f=='A' else 'S';title=(NAMES if ((i%2==0)==(f=='A')) else HANDS)[i]
            cards+=f'<div class="card"><b>{key}</b>　{title}　·　图顶 {top}<div class="cut">{svg(key)}</div></div>'
    pages.append(page(sh+1,f'窗面 {sh*2+1:02d}—{sh*2+2:02d}',f'<p>单面打印 A4，选择「实际大小 / 100%」。每幅外框 66 × 78 mm。直尺量下方标尺，再沿色块外缘裁。</p><div class="cards">{cards}</div><div class="rule"></div><small>50 mm 校尺　｜　两面各裱一片薄硬纸。按第 4–5 页夹带合板。</small>'))
def diagram(inner=True):
    # Plan view, N is away from maker in both diagrams, dimensions are physical scale.
    rows=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 88 98" style="width:88mm;height:98mm">','<rect x="10" y="10" width="66" height="78" fill="#f0e4c7" stroke="#303b3d" stroke-width=".3"/>']
    for x,color,name in [(15,'#31558b','L'),(43,'#a84f35','C'),(71,'#31558b','R')]:
        if inner:
            rows.append(f'<rect x="{x-1.5}" y="10" width="3" height="78" fill="{color}" opacity=".33"/><rect x="{x-1.5}" y="15" width="3" height="68" fill="{color}"/>')
        else:rows.append(f'<path d="M{x} 10 V88" stroke="{color}" stroke-width="3" stroke-dasharray="2 1"/>')
        north=(name!='C')==inner; yy=24 if north else 74;sgn=1 if north else -1
        rows.append(f'<path d="M{x-2} {yy+sgn*4} L{x} {yy} L{x+2} {yy+sgn*4}" stroke="#262c2b" fill="none" stroke-width=".8"/><text x="{x}" y="8" text-anchor="middle" font-size="3">{name}</text>')
    rows.append('<text x="4" y="14" font-size="4">N</text><text x="4" y="88" font-size="4">S</text><path d="M22 49h9 M54 49h9" stroke="#555" stroke-dasharray="1 1" stroke-width=".4"/><text x="29" y="94" font-size="3.4">66 × 78 mm</text></svg>')
    return ''.join(rows)
pages.append(page(4,'先对准两条短边',f'''<p>准备 12 片 66 × 78 mm 的 0.5–0.8 mm 薄硬纸、3 根 3 mm 宽约 85 cm 长的无弹扁带、剪刀、直尺与纸胶。L、R 用相同的浅色带，C 可另选浅色。</p>
<h2>两幅图，共用一块板</h2><p>每幅图各裱一片薄硬纸。A 图顶是 N 端，B 图顶是 S 端。把 A 举正，像翻日历一样绕短边转到背面，B 应直立。左右不交换，图案无需镜印。先在 12 片无图的内面用铅笔写面号、N 与 S。</p>
<div class="pair"><div><h3>夹层内面 · 可涂胶</h3>{diagram(True)}</div><div><h3>板间自由跨段 · 全部无胶</h3>{diagram(False)}</div></div>
<p>两图的 N 均朝工作台远侧。三条带中心离左边 5、33、61 mm。实色条为夹层带胶区，离两短边各 5 mm；把两片卡贴合用的薄胶可涂在夹层其余空地，距四边留 5 mm。仅在两片卡之间用胶，外面和绕边无胶。终端只涂到实际带端。</p>
<p>右图在每一对板之间重复。外带从下层本板 N 端折往上层下一板 S 端；中带从本板 S 到下一板 N。长向箭头标明各带行进方向。</p>'''))
rows=''
for i in range(1,7):
    out='中点→N' if i==1 else 'S→中点' if i==6 else 'S→N'
    mid='中点→S' if i==1 else 'N→中点' if i==6 else 'N→S'
    span=f'{i}A → {i+1}B 间，L/R 向 S，C 向 N' if i<6 else '剪尾，封 6A'
    rows+=f'<tr><td>{i}</td><td>{out}</td><td>{mid}</td><td>{span}</td></tr>'
def folds():
    panels = []
    for k,label in enumerate(['1B 内面 · 起带','1A 图面 · 折回','2B 内面 · 再折','2A 图面 · 续穿']):
        items=['<rect x="10" y="10" width="36" height="40" fill="'+('#e4c9a7' if k%2==0 else '#b4c4ba')+'" stroke="#46504a" stroke-width=".5"/>']
        for x,outer in [(13,True),(28,False),(43,True)]:
            north=outer==(k%2==0); start=30 if k==0 else (50 if north else 10)
            end=3 if north else 57; sg=1 if north else -1
            dash=' stroke-dasharray="2 1"' if k%2 else ''
            col='#31558b' if outer else '#a84f35'
            items.append(f'<path d="M{x} {start} V{end}" stroke="{col}" stroke-width="2" {dash}/><path d="M{x-2} {end+sg*3} L{x} {end} L{x+2} {end+sg*3}" fill="none" stroke="{col}" stroke-width=".9"/>')
        panels.append('<div><svg viewBox="0 0 56 61">'+''.join(items)+'</svg><br>'+label+'</div>')
    return '<div class="folds">'+''.join(panels)+'</div>'
pages.append(page(5,'按层穿三根连续带',f'''<div class="steps"><h2>01　起头</h2><p>桌上放 1B，图朝下、N 远 S 近。把三根带的一端放在夹层横向中线上。L、R 的长尾向远端 N，C 向近端 S。按第 4 页胶区粘好，盖 1A，图朝上，N 仍朝远。全程不转动纸堆。</p>
<h2>02　第一组跨带</h2><p>把两根外带沿 1A 的 N 边折回，平放穿过图面，尾伸出 S；中带沿 S 边折回，尾伸出 N。把 2B 图朝下盖在这三根自由带上，N 朝远。截面自下而上为「1B · 夹带 · 1A ／ 自由带 ／ 2B」。</p>
<h2>03　合板并重复</h2><p>将露出的带分别绕过 2B 的短边，折上 2B 无图的内面。L/R 从 S 到 N，C 从 N 到 S。把这段固定在夹层，盖 2A。按同法续做 3、4、5、6。自由跨带先在边缘各垫一层普通纸作微量放松，胶定形后抽走；各带等松。每封一板先试相邻两板从相反边能贴合。</p>
<h2>04　收尾与启动</h2><p>6B 内面三带到中线即剪尾，胶合 6A。胶干后捏 1 号板两条长边提起，令其余板自然垂下。先使 1B 朝自己、图顶朝上，朝能让 1A 与 2B 贴合的一侧缓缓转动首板半圈，读「手套落下」。待全部落稳，向回翻，让 1B 再朝自己，读「伸手接住」。若停在一对板，先看自由段是否误粘或三带松紧不齐。</p></div>
<table><thead><tr><th>板</th><th>L/R 夹层</th><th>C 夹层</th><th>出带后的位置</th></tr></thead><tbody>{rows}</tbody></table><h3>工作台俯视 · N 始终朝远</h3>{folds()}'''))
body='<p>两次均从 1 号板向 6 号板传播。每列是一扇已经显露的窗。图旁标明视线前的丝带。末端的 1B 与 6A 无带。</p>'
for mode,title in [('glove','手套落下'),('hands','伸手接住')]:
    body+=f'<h2>{title}</h2><div class="film">'
    for i,f,top,lanes,t in frames[mode]:
        key=str(i)+f
        body+=f'<div><div class="mini">{svg(key)}'
        for lane in lanes:
            if lane in 'LCR':
                pos={'L':5,'C':33,'R':61}[lane]
                body+=f'<i style="left:{(pos-1.5)/66*100}%"></i>'
        body+=f'</div><b>{key}</b> · {top}↑<br>{lanes}</div>'
    body+='</div>'
body+='<h2>看出先后</h2><p>同一物理板只翻转一次。板叠合时切换到另一条短边作铰。当第 2 至 6 板依次侧立时读取其上一板；最后一板落稳时读取第六窗。这样可以避开上一板暂时被盖住的瞬间。数字演示的侧视图显示每块板 N 端与角度。</p><p>本包按零厚度机构验证带长、接触边、朝向和遮挡。纸厚、胶层、带摩擦和重力翻落的可靠性尚待实体试制。三组带长与夹层朝向可按第 4 页作工作台核查。</p>'
pages.append(page(6,'把六扇窗连起来读',body))
css="""@page{size:210mm 297mm;margin:0}*{box-sizing:border-box}body{margin:0;font-family:"Noto Sans CJK SC",sans-serif;color:#293433}section{width:210mm;height:297mm;padding:12mm 14mm;break-after:page;overflow:hidden}section:last-child{break-after:auto}header{display:flex;justify-content:space-between;align-items:center;border-bottom:.3mm solid #4b5b51;padding-bottom:2mm;font-size:9pt}header span{font:8pt sans-serif;letter-spacing:.6pt}h1{font:600 24pt "Noto Serif CJK SC",serif;margin:4mm 0}h2{font-size:14pt;margin:4mm 0 1mm}h3{font-size:11pt}p{font-size:10pt;line-height:1.7;margin:2mm 0}.cards{display:grid;grid-template-columns:1fr 1fr;gap:6mm 7mm;margin:5mm auto;width:152mm}.card{font-size:8.4pt}.card b{font-size:11pt}.cut{width:66mm;height:78mm;outline:.15mm solid #333;margin-top:2mm}.cut svg,.mini svg{width:100%;height:100%;display:block}.rule{width:50mm;height:2mm;border:solid #222;border-width:0 .3mm .3mm;margin-top:5mm}small{font-size:9pt}.pair{display:flex;gap:3mm}.pair h3{margin:2mm 0}.steps p{margin:0}.steps h2{margin:3.4mm 0 1mm}.folds{display:flex;gap:4mm;font-size:9pt}.folds div{width:36mm}.folds svg{width:28mm;height:31mm;display:block}.folds br{display:none}table{width:100%;border-collapse:collapse;margin:4mm 0;font-size:9pt}th,td{text-align:left;padding:1.5mm;border-bottom:.2mm solid #b6b6a9}th{background:#e6e4d5}.film{display:grid;grid-template-columns:repeat(6,1fr);gap:2mm;font-size:8pt}.mini{position:relative}.mini i{position:absolute;top:0;bottom:0;width:4.545%;background:#e6d4a8;opacity:.93}.film b{font-size:11pt}"""
dest=BASE/'print/toybook.html'
dest.write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>沿窗落下的蓝手套 · 原尺寸打印包</title><style>'+css+'</style>'+''.join(pages)+'</html>')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
    tab=browser.new_page();tab.set_content(dest.read_text());tab.evaluate('document.fonts.ready');tab.pdf(path=str(BASE/'print/toybook.pdf'),prefer_css_page_size=True,print_background=True);browser.close()
