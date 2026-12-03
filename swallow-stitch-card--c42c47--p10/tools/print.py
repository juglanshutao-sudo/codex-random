"""Generate two standalone A4 PDFs with Chromium. Refuses to replace existing files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,json
from playwright.sync_api import sync_playwright
from ledger import ROOT,cards,explore
from html import escape

CSS="""@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;color:#273e32;font-family:'Noto Sans CJK SC',sans-serif}.page{position:relative;width:210mm;height:297mm;page-break-after:always;overflow:hidden}.page:last-child{page-break-after:auto}.top,.foot,.plate,.legend,.notes{position:absolute;left:19mm;right:19mm}.top{top:18mm;border-bottom:1.4pt solid #344638;padding-bottom:3mm;display:flex;justify-content:space-between;font-size:10pt}.name{position:absolute;left:19mm;top:38mm}.name p{margin:0;color:#7b4934;font-size:11pt}.name h1{margin:1mm 0;font-family:'Noto Serif CJK SC',serif;font-size:30pt}.face{position:absolute;right:19mm;top:45mm;font-size:14pt}.plate{top:81mm;border-top:.5pt solid #b1a68f;border-bottom:.5pt solid #b1a68f}.plate svg{display:block;width:100%}.legend{top:190mm;font-size:10pt;line-height:1.9}.notes{top:217mm;font-size:11pt;line-height:1.95}.notes strong{font-size:13pt}.foot{bottom:15mm;border-top:.6pt solid #888;padding-top:3mm;display:flex;justify-content:space-between;font-size:9pt}.reg{position:absolute;width:5mm;height:5mm;border:.7pt solid #555;border-radius:50%;display:grid;place-items:center;font:12pt/1 sans-serif}.tl{left:10mm;top:9mm}.tr{right:10mm;top:9mm}.bl{left:10mm;bottom:9mm}.br{right:10mm;bottom:9mm}.ruler{display:inline-block;width:50mm;border-left:1pt solid;border-right:1pt solid;border-bottom:1pt solid;text-align:center;height:6mm;line-height:4mm}"""
CSS += """.slip{position:absolute;left:19mm;right:19mm;top:248mm;font-size:9pt;color:#354a3d}.slip b{display:block;font-size:9.5pt;margin-bottom:1.2mm}.cells{display:grid;grid-template-columns:repeat(15,1fr);width:154mm}.cells span{border:.5pt solid #8e9787;border-right:0;border-bottom:0;height:5.8mm;text-align:center;font:10pt/5.8mm sans-serif}.cells span:nth-child(15n){border-right:.5pt solid #8e9787}.cells span:nth-child(n+16){border-bottom:.5pt solid #8e9787}.slip code{font-size:9pt;overflow-wrap:anywhere}.branchline{line-height:2.15;word-spacing:4mm}"""
def slip(index,c,side,path,solution):
    prefix=f'Y{index+1}/'
    if solution:
        code=prefix+'-'.join(map(str,path))
        return f'<div class="slip"><b>回到屏幕重放本解</b><code>{code}</code><br>在「纸码接续」输入此码，打开「针序与回看」逐针检视。</div>'
    if side==0:
        grid=''.join('<span>'+('1' if i==0 else '')+'</span>' for i in range(30))
        return f'<div class="slip"><b>纸码 {prefix}　每格记一孔，回屏时用短横线相连。</b><div class="cells">{grid}</div></div>'
    return '<div class="slip"><b>岔路草记　翻到下一面，检查落孔尚余的出口。</b><div class="branchline">第_____针　从_____孔　试至_____孔　下一面可走____________<br>回到第_____针　另试_____孔　下一面可走____________</div></div>'

def pages(browser,cards_data,solution):
    pg=browser.new_page();pg.set_content('<meta charset="utf-8">')
    pg.add_script_tag(path=str(ROOT/'src/drawing.js'))
    out=[]
    for index,c in enumerate(cards_data):
        result=explore(c)
        for side in range(2):
            name=c[['front','back'][side]];face=['正面','背面'][side];path=result['example'] if solution else [c['start']]
            svg=pg.evaluate('([c,s,r,a])=>diagram(c,s,r,{paper:true,answer:a})',[c,side,path,solution])
            marks=''.join('<div class="reg '+p+'">+</div>' for p in ('tl','tr','bl','br'))
            notes=('起孔 '+str(c['start'])+'　完整针序（数字是孔号）<br>'+escape(' → '.join(map(str,path)))+'<br>穷举得 '+str(result['solutions'])+' 条解，穿完最后一条必走线即收针。' if solution else
                ('从背面穿出 '+str(c['start'])+' 孔，针尖来到正面。' if side==0 else '沿纸张长边左右翻转，同号孔正反重合。')+'每次沿本面的线穿入下一孔，翻到另一面再选。<br>每条线在本面最多走一次。两面实线全部走过即可收针。<br>开工前用 50 mm 标尺确认印样大小，并透光检查四个对位标。')
            legend=('线段上的小数字是该针在全程中的次序。孔旁数字为孔号。' if solution else '━━ 必走线　　 ┈┈ 可选线　　 ⊙ 针孔（在中心点预先打孔）')
            out.append(f'<section class="page">{marks}<div class="top"><b>燕归针线社</b><span>一线两面 · '+('独立答案册' if solution else '双面穿线纸样')+f'</span></div><div class="name"><p>针样 {index+1:02d} / {c["kind"]} · {c["name"]}</p><h1>{name}</h1></div><div class="face">{face}</div><div class="plate">{svg}</div><div class="legend">{legend}</div><div class="notes">{notes}</div>{slip(index,c,side,path,solution)}<div class="foot"><span>原大 100% · A4 · 双面长边翻转</span><span class="ruler">50 mm</span></div></section>')
    pg.set_content('<meta charset="utf-8"><style>'+CSS+'</style>'+''.join(out));pg.evaluate('document.fonts.ready');return pg
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);args=ap.parse_args();folder=args.out.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    dests=[folder/'cards-a4.pdf',folder/'answer-key.pdf']
    if any(d.exists() for d in dests):ap.error('目标已有同名文件，请选择新的输出目录')
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        for answer,d in enumerate(dests):
            pg=pages(b,cards(),bool(answer));pg.pdf(path=d,print_background=True,prefer_css_page_size=True);pg.close();print(d)
        b.close()
