"""Rebuild browser data and six role PDFs with Chromium + PyMuPDF."""
import os
import json
import shutil
import sys
import tempfile
from pathlib import Path
from html import escape
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from play import ROLES, SCENES, OBJECTS, WITNESS
import pymupdf as fitz
from playwright.sync_api import sync_playwright

incoming = {key: [] for key in SCENES}
for sc in SCENES.values():
    for _, cue, target in sc['choices']:
        incoming[target].append(cue)
def book(role):
    name, job, note = ROLES[role]
    seq = [k for k,sc in SCENES.items() if sc['role'] == role]
    pages = []
    def sheet(part):
        page = len(pages) + 1
        pages.append(f'<section><header>堤脚广播站　／　末次播音<span>缺席者的提词本</span></header>{part}<footer>{job}　·　{name}<span>{page:02d}</span></footer></section>')
    index = ''
    for i,k in enumerate(seq,2):
        tokens = '　'.join(incoming[k]) or '三人就位后，由你开场'
        index += f'<tr><td>{tokens}</td><td>{i:02d}</td></tr>'
    sheet(f'<h4>末班节目　·　三人分读本</h4><h1>{job}</h1><h2>{name}</h2><p class="note">{note}</p><b>只听句末，再翻页</b><table>{index}</table><p class="small"><b>开场物证　□ 搪瓷碗　□ 桃核</b><br>三人都听周南的第一个尾词，在上方圈记或默记。周南末次交麦前会复报物证；末场若忘记，请说「请重报物证」，周南照圈记复读物证句。若圈记漏了，请第二段演员报出当时接入词，补记后继续原页。</p><p class="small">三人各持一册。周南先读。听见上一位完整收束句后的停顿，只有本册索引收录该尾词才接读。念正文，再任选一句有边线的收束句念到底。括注和标题默看。漏听时说「请重报末句」，原说话人只复述已选的一句。听到「堤脚广播站，收播」全体闭幕。</p>')
    for k in seq:
        sc = SCENES[k]
        cue = '／'.join(incoming[k]) or '三人就位'
        paras = [f'<p>{p}</p>' for p in sc['paragraphs']]
        if k in WITNESS:
            lines = ''.join(f'<p><b>〔{word}〕</b>{line}</p>' for word,line in zip(OBJECTS,WITNESS[k]))
            note = '<div class="witness"><h5>物证句　／　照开场只念一行，方括号默看</h5>'+lines+'</div>'
            if not sc['choices']:
                note += '<h5>两路同读</h5>'
            paras.insert(len(paras) if sc['choices'] else len(paras)-1,note)
        body = ''.join(paras)
        opts = ''.join(f'<div class="opt">{prefix}<strong>{word}</strong>。</div>' for prefix,word,_ in sc['choices'])
        tail = f'<h5>任选一句念出　／　把声音交出去</h5>{opts}' if opts else '<h5>播毕　／　全体闭幕</h5>'
        sheet(f'<h4>接入　·　{cue}</h4><h2>{sc["title"]}</h2><p class="note">〔{sc["direction"]}〕</p><article>{body}</article>{tail}')
    if len(pages)%4:
        sheet('<h4>排后留底　／　可选</h4><h2>本场节目单</h2><p>闭幕后把各人说过的尾词依次记下，便能照原路线再演一次。</p><div class="log">开场交出的词<br>__________<br>第二次交接<br>__________<br>第三次交接<br>__________<br>末次交接<br>__________</div>')
    while len(pages)%4:
        sheet('<h4>封底　／　失接时翻回首页</h4><h2>请重报末句</h2><p>原说话人照刚才的选择再读一遍，其他两人只查各自首页的接入索引。</p><p>广播里若已听见「堤脚广播站，收播」，放下本册，静候一息。</p>')
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><style>'+PRINT+'</style>'+''.join(pages)
PRINT = """
@page{size:148mm 210mm;margin:0}*{box-sizing:border-box}body{margin:0;color:#131313;font:11pt/1.65 'Noto Serif CJK SC','Songti SC',serif}
section{height:210mm;padding:10mm 12mm 14mm;position:relative;break-after:page}section:last-child{break-after:auto}
header,footer,h4,h5,td,.small{font-family:'Noto Sans CJK SC','Microsoft YaHei',sans-serif}
header,footer{font-size:8pt;letter-spacing:.07em;border-bottom:.6pt solid;padding-bottom:2mm}span{float:right}footer{position:absolute;bottom:8mm;left:12mm;right:12mm;border:0;border-top:.6pt solid;padding-top:2mm}
h1{font-size:33pt;line-height:1.1;margin:3mm 0}h2{font-size:20pt;line-height:1.3;margin:1mm 0 4mm}h4,h5{font-size:9pt;letter-spacing:.06em;margin:5mm 0 2mm}h4{margin-top:7mm}
.note{font:9.5pt/1.65 'Noto Sans CJK SC',sans-serif;margin:3mm 0 4mm}.small{font-size:8.5pt;line-height:1.65}p{margin:3mm 0}b{font-size:10pt}table{width:100%;border-collapse:collapse;margin:1.5mm 0}td{border-bottom:.5pt solid #999;padding:1mm 0;font-size:9pt}td:last-child{text-align:right}
.witness{border-top:.5pt solid #666;border-bottom:.5pt solid #666;margin:2.5mm 0;padding:1.5mm 0}.witness h5{margin:0 0 1mm}.witness p{font-size:10pt;margin:1mm 0}.opt{border-left:1.5pt solid;padding:1.5mm 3mm;margin:1.6mm 0;font-size:10pt}.log{line-height:2.1;margin:6mm 0}strong{font-family:'Noto Sans CJK SC',sans-serif}
"""
def impose(source, dest):
    src = fitz.open(source)
    out = fitz.open()
    w,h = src[0].rect.width,src[0].rect.height
    # ISO A4 landscape, A5 leaves aligned about the center fold.
    W,H = 297*72/25.4,210*72/25.4
    n = len(src)
    for i in range(n//4):
        for pair in ((n-1-2*i,2*i),(2*i+1,n-2-2*i)):
            spread = out.new_page(width=W,height=H)
            for j,idx in enumerate(pair):
                left=W/2-w if j==0 else W/2
                spread.show_pdf_page(fitz.Rect(left,0,left+w,H),src,idx)
    out.save(dest,garbage=4,deflate=True)
    out.close()
    src.close()

def browser(p):
    executable=os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
    return p.chromium.launch(executable_path=executable,args=['--no-sandbox'])
if __name__ == '__main__':
    (ROOT/'books').mkdir(exist_ok=True)
    data=dict(roles=ROLES,scenes=SCENES,objects=OBJECTS,witness=WITNESS)
    (ROOT/'script-data.js').write_text('const PLAY = '+json.dumps(data,ensure_ascii=False,indent=2)+';\n')
    with sync_playwright() as p:
        b=browser(p)
        for role in ROLES:
            page=b.new_page()
            page.set_content(book(role))
            page.evaluate('document.fonts.ready')
            target=ROOT/'books'/f'{role}.pdf'
            page.pdf(path=str(target),prefer_css_page_size=True,print_background=True)
            impose(target,ROOT/'books'/f'{role}-fold.pdf')
            page.close()
        b.close()
