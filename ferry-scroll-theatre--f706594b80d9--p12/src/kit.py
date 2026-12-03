"""Rebuild the native PDF, assembled from the same original scroll and mask."""
from pathlib import Path
import json
import shutil
from playwright.sync_api import sync_playwright
from local_server import serving
from geometry import CUES, HEIGHT, LENGTH, LEADER, MASK, OVERLAP, SCALE, SHEET_STARTS, SHEET_ENDS, WINDOW

ROOT = Path(__file__).resolve().parents[1]
SCORE = json.loads((ROOT / "src/score.json").read_text())
(ROOT/"assets/score.js").write_text("const SCORE = " + json.dumps(SCORE,ensure_ascii=False) + ";\n")
css = """
@page {size:297mm 210mm;margin:0}
*{box-sizing:border-box}
body{margin:0;color:#203531;font:11pt "Noto Sans CJK SC",sans-serif}
.page{position:relative;width:297mm;height:210mm;overflow:hidden;page-break-after:always;padding:12mm 15mm}.page:last-child{page-break-after:auto}
h1,h2{font-family:"Noto Serif CJK SC",serif;margin:0}h1{font-size:24pt}h2{font-size:16pt}p{margin:1.5mm 0;line-height:1.5}
small,.small{font-size:9pt}.imprint{font:8pt monospace;letter-spacing:1.5pt;color:#984430}
.header{display:flex;align-items:baseline;justify-content:space-between;border-bottom:.3mm solid #a6a794;padding-bottom:2mm}
.diagram{position:absolute;left:15mm;top:50mm;width:192mm;height:72mm;outline:.3mm dashed #963d2b}
.diagram img{width:100%;height:100%}
.notch{position:absolute;left:0;top:-10mm;width:192mm;height:10mm;overflow:visible}
.notch-label{position:absolute;left:calc(50% + 4mm);top:-6mm;font-size:8pt}
.readmark{position:absolute;top:3mm;width:2.4mm;height:2mm;transform:translateX(-50%);display:block}
.cue-id{position:absolute;top:1mm;margin-left:2mm;color:#6b5946;font:7pt monospace}
.instructions{position:absolute;left:217mm;top:45mm;width:64mm;font-size:10pt}.instructions p{margin-bottom:4mm}
.foot{position:absolute;left:15mm;right:15mm;bottom:10mm;display:flex;align-items:end;justify-content:space-between;border-top:.2mm solid #a6a794;padding-top:2mm;font-size:9pt}
.ruler{display:inline-block;width:50mm;height:3mm;border:.35mm solid #203531;border-top:0;vertical-align:middle;margin-right:2mm}
.strip{position:absolute;left:15mm;top:34mm;height:80mm;outline:.22mm solid #52675e;overflow:hidden}
.band{height:8mm;position:relative;background:#f2ecdf;color:#333;font:7pt monospace;border-bottom:.15mm dotted #6a776a;margin:0;overflow:hidden}
.band b{position:absolute;bottom:0;border-left:.35mm solid #984430;padding-left:1mm;font-size:8pt;white-space:nowrap}
.art{position:relative;height:72mm;overflow:hidden}.art img{position:absolute;top:0;height:72mm;max-width:none}
.joint{position:absolute;top:0;height:8mm;border-left:.23mm dashed #9b4432;font-size:6pt;line-height:1;padding:1mm;color:#8c4433}
.strip-note{position:absolute;left:15mm;right:15mm;top:124mm}
.score-grid{display:grid;grid-template-columns:1fr 1fr;gap:4mm 10mm;margin-top:6mm}.cue{border-top:.3mm solid #a9a590;padding-top:2mm}.cue h2{font-size:14pt}.cue b{color:#984430;font-size:9pt}.cue p{font-size:10pt}.cue small{display:block;color:#405349}
"""
def header(title,label):
    return f'<div class="header"><h2>{title}</h2><span class="imprint">{label}</span></div>'
def footer(number):
    return f'<div class="foot"><div><span class="ruler"></span> 50 mm 校准线 · 按实际大小打印</div><span>河岸纸剧社 &nbsp; {number} / 6</span></div>'
def sheet(body):
    return '<section class="page">'+body+'</section>'
def readmark(position):
    return f'<svg class="readmark" style="left:{position}" viewBox="0 0 24 20" aria-hidden="true"><path d="M0 0H24L12 20Z" fill="#141414"/></svg>'

pages = [sheet(header("河岸最后一盏灯", "THE FERRY SCROLL / STAGE TEMPLATE") + """
<p>① 固定景窗与影片　A4 横向 · 100% 实际大小。先量页脚的 50 mm 校准线。</p>
<div class="diagram"><img src="../assets/shadow.svg"><svg class="notch" viewBox="0 0 192 10"><path d="M94 10V2H98V10" fill="none" stroke="#a63c2f" stroke-width=".18" stroke-dasharray=".8 .4"/><path d="M96 0V1.5" stroke="#a63c2f" stroke-width=".18"/><path d="M94.8 5H97.2L96 7Z" fill="#141414"/></svg><span class="notch-label">4 × 8 mm 读数口 · 沿虚线开口</span></div>
<div class="instructions"><h2>做一座纸剧场</h2><p>取内宽约 240 mm、内高至少 100 mm 的纸箱。照左方外框开一个 192 × 72 mm 景窗，在上边中央开一个 4 × 8 mm 小读数口。</p>
<p>用透明片描下黑影与外框，贴在窗里，影子朝前。若用普通纸，剪下黑影夹在两条透明胶带间，按原位贴回窗内。</p>
<p>在箱内左右各穿一根转轴，轴线在景窗左右各约 12 mm 处。轴可以用铅笔。保留背面开口，便于装卷。</p></div>
<div style="position:absolute;left:15mm;top:130mm;width:190mm"><h2>装上画卷</h2>
<p>按 1–4 页段顺序接好画带。将左右空白引纸贴在两根转轴上，先把长卷卷至右轴，首幕朝观众。把带面贴近景窗背面，8 mm 标记带藏在窗顶，三角标完整出现在小窗中央、箭尖对准上方短线时即为停点。慢转左轴收卷，回摇时转右轴。</p><p class="small">短暂停顿时，两轴稍加张力。窗内阴影中心距窗左约 111.4 mm。纸箱、两根轴、透明片或透明胶带、胶水、纸和剪刀需自行准备。</p></div>
""" + footer(1))]
for i in range(4):
    start = SHEET_STARTS[i]
    body_width = SHEET_ENDS[i] - start
    span = body_width + (OVERLAP if i < 3 else 0)
    band = ""
    for j, offset in enumerate(CUES):
        centre = offset + WINDOW / 2
        if start <= centre < start + span:
            left = f"{(centre-start)*SCALE}mm"
            band += readmark(left) + f'<span class="cue-id" style="left:{left}">{j+1:02}</span>' 
    if i>0: band += '<span class="joint" style="left:0"></span>'
    if i<3: band += f'<span class="joint" style="left:{body_width*SCALE}mm"></span>'
    if i==0: band += '<b style="left:1mm">左轴 / 起</b>'
    if i==3: band += f'<b style="left:{(LENGTH-start)*SCALE+2}mm">右轴 / 止</b>'
    body=header(f'画带 {i+1} / 4', "SCROLL STRIP / CUT AT OUTSIDE RULE")
    body+= f'<div class="strip" style="width:{span*SCALE}mm"><div class="band">{band}</div><div class="art"><img src="../assets/river.svg" style="left:{-start*SCALE}mm;width:{LENGTH*SCALE}mm"></div></div>'
    body+= '<div class="strip-note"><h2>沿画带外框裁下，保留上沿标记带。</h2><p>把下一段的左边覆到本段右端赭色虚线，重合 9.6 mm。对齐上下边与重复的河岸图案，从背面粘牢。不要把接边重复计入卷长。</p><p>第一段开头和第四段结尾各有 38.4 mm 空白，供固定左右转轴。成卷长 998.4 mm，高 80 mm。实景高度 72 mm。</p></div>'
    pages.append(sheet(body+footer(i+2)))
rows = []
for i,c in enumerate(SCORE):
    rows.append(f'<div class="cue"><h2>{i+1:02}　{c["name"]}　<small style="display:inline;font-weight:400">{c["en"]}</small></h2><p><b>{c["speaker"]}</b>　{c["line"]}</p><p><b>{c["reply"]}</b>　{c["answer"]}</p><small>{c["action"]}</small></div>')
pages.append(sheet(header("五幕表演谱","PERFORMER’S SCORE / TWO VOICES") + '<p>每当带顶的 ▼ 对准景窗中央，就到达一个停点。可分角念白，末句后再动手。</p><div class="score-grid">'+''.join(rows)+'</div>'+footer(6)))
out = ROOT/"kit/print.html"
out.write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>河岸最后一盏灯 · 印刷演出套件</title><style>'+css+'</style>'+''.join(pages)+'</html>')
with serving(ROOT) as origin, sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'))
    page = browser.new_page()
    page.goto(origin + "/kit/print.html")
    page.evaluate("document.fonts.ready")
    page.pdf(path=str(ROOT/"kit/ferry-scroll.pdf"),print_background=True,prefer_css_page_size=True)
    browser.close()
