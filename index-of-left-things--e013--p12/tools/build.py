"""Build the static reading rooms and print master from one manuscript."""
import json
from html import escape
from pathlib import Path
from make_slips import render_slips
ROOT = Path(__file__).resolve().parents[1]
book = json.loads((ROOT / "story.json").read_text())
objects = {o["id"]:o for o in book["objects"]}
routes = book["routes"]
slips = json.loads((ROOT / "slips.json").read_text())
def page_for(i): return 2 + (int(i)-1)//2
def doc(title,content,css="style.css"):
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#f4f0e6"><link rel="icon" href="data:,"><title>{title}</title><link rel="stylesheet" href="{css}"></head><body>{content}</body></html>"""
def header(prefix):
    return f"""<a class="skip" href="#main">跳至正文</a><header class="top"><a href="{prefix}index.html" class="brand"><span class="tracks" aria-hidden="true"></span>芦湾站<span class="desk">遗物室</span></a><nav aria-label="主导航"><a href="{prefix}index.html#catalogue">物件总目</a><a href="{prefix}paper.pdf">纸本 PDF <span aria-hidden="true">↗</span></a></nav></header>"""
def footer(prefix):
    return f"""<footer><span>芦湾站遗物室</span><a href="{prefix}index.html">回到卷首 ↑</a></footer>"""
def route_cards():
    return "".join(f"""<a class="route" href="objects/{r['steps'][0]}.html"><span class="seal">{r['sign']}</span><span><b>{r['name']}</b><small>{r['question']}</small></span><em aria-hidden="true">↗</em></a>""" for r in routes)
def catalog():
    rows = "".join(f"""<a href="objects/{n}.html"><span class="num">{n}</span><strong>{o['name']}</strong><small>{o['time']}</small><span aria-hidden="true">↗</span></a>""" for n,o in objects.items())
    return f"""<section id="catalogue" class="catalog"><h2>物件总目</h2><div>{rows}</div></section>"""
intro = f"""<main id="main"><section class="spread"><div class="lead"><p class="kicker"><i></i> 末班车清点簿</p><h1>失物<span>索引</span></h1><p class="synopsis">{book['intro']}</p><div class="covermeta"><span>九月廿六</span><span>16:10 — 17:10</span></div></div><figure class="plate"><img src="art/plate.webp" alt="深蓝底的物件印相，依次标出蓝车票、搪瓷杯与铜钥匙。"><figcaption><span>图版一　／　清点桌上的三件留物</span><b>01 · 02 · 03</b></figcaption></figure></section><section id="routes" class="paths"><div class="sectionhead"><h2>从哪份口供读起？</h2><span>每路四条　·　可随互见改道</span></div><div class="routes">{route_cards()}</div></section>{catalog()}<section class="compareentry"><a href="slips/window.html">翻开对读纸签 ↗</a><p>并排读两件失物的口供，留下一句自己的疑问。</p></section></main>"""
(ROOT/"index.html").write_text(doc(book["title"],header("")+intro+footer("")))
def body_text(o):return "".join(f"<p>{escape(t)}</p>" for t in o["body"])
def article(o):
    n=o["id"]
    links="".join(f"""<a href="{dest}.html"><small>{dest}</small><span>{why}<b>{objects[dest]['name']}</b></span><span aria-hidden="true">↗</span></a>""" for dest,why in o["refs"])
    for slip in slips:
        if n in slip["objects"]:
            links += f'<a class="comparelink" href="../slips/{slip["id"]}.html">对读纸签　{slip["name"]} ↗</a>'
    if n!="10":
        r=next(r for r in routes if n in r["steps"])
        pos=r["steps"].index(n); dest=r["steps"][pos+1]
        trail=f"""<div class="eyebrow">{r['sign']}路　／　{r['name']}<span>{pos+1} / 4</span></div>"""
        onward=f"""<a class="onward" href="{dest}.html"><span>沿{r['sign']}路续读</span><b>{dest}　{objects[dest]['name']}</b><i aria-hidden="true">→</i></a>"""
    else:
        trail='<div class="eyebrow">三路合卷　／　末行<span>4 / 4</span></div>'
        onward='<a class="onward" href="../index.html#routes"><span>合卷之后</span><b>换一份口供重读</b><i aria-hidden="true">→</i></a>'
    jump=f'<a class="jumprefs" href="#references">互见 {len(o["refs"])} 条 ↓</a>'
    trail=trail.replace("</div>",jump+"</div>")
    return f"""<main id="main" class="reader">{trail}<div class="reading-grid"><aside class="filetab"><small>遗物编号</small><strong>{n}</strong><div></div><small>纸本页码</small><b>P. {page_for(n):02d}</b></aside><article><p class="spec">{o['detail']}</p><h1>{o['name']}</h1><div class="byline"><time>{o['time']}</time>　／　{o['voice']}</div><div class="prose">{body_text(o)}</div>{onward}</article><aside class="related" id="references" tabindex="-1"><h2>互见条目</h2>{links}<a class="all" href="../index.html#catalogue">翻物件总目 →</a></aside></div></main>"""
(ROOT/"objects").mkdir(exist_ok=True)
for n,o in objects.items():
    (ROOT/"objects"/f"{n}.html").write_text(doc(f"{n} {o['name']} · 失物索引",header("../")+article(o)+footer("../"),"../style.css"))
def paper_link(n):return f'<a href="#o{n}">{n} {objects[n]["name"]} · p{page_for(n)}</a>'
def leaf(content,p):
    return f'<section class="leaf"><header>芦湾站遗物室　／　末班车清点簿</header>{content}<footer><a href="#contents">失物索引　·　总目</a><b>{p:02d} / 06</b></footer></section>'
toc='<div id="contents"></div><h1>失物索引</h1><p class="intro">'+book['intro']+'</p><h2>三条阅读路线</h2>'
for r in routes:
    toc+=f'<p class="proute"><b>{r["sign"]}　{r["name"]}</b>　{r["question"]}<br>'+"　→　".join(f'<a href="#o{n}">{n} / p{page_for(n)}</a>' for n in r["steps"])+'</p>'
toc+='<h2>物件总目</h2><div class="tocgrid">'+''.join(paper_link(n) for n in objects)+'</div><p class="instructions">可沿一条路线读到末行，也可依每条下方的互见改道。物号和印刷页码适用于单、双面打印。</p>'
# External links are deliberately confined to the colophon on the contents leaf.
toc+='<p class="source">形式参照　<a href="https://directory.eliterature.org/node/5087">《253》馆藏目录 ↗</a></p>'
toc+='<p class="paper-pair"><b>对读纸签 · 门的衣裳</b>　'+paper_link("03")+' ↔ '+paper_link("02")+'<br>这两份口供各自想留下什么？　我的疑问　________________</p>'
pages=leaf(toc,1)
for i in range(0,len(objects),2):
    content=""
    for n in list(objects)[i:i+2]:
        o=objects[n]
        row="；".join(f"{why} → {paper_link(dest)}" for dest,why in o["refs"])
        rr=next((r for r in routes if n in r["steps"]),None)
        if n=="10": more='<a href="#contents">合卷 · 换路重读 → 总目 p1</a>'
        else: more='沿'+rr['sign']+'路续读　'+paper_link(rr["steps"][rr["steps"].index(n)+1])
        content+=f'<article id="o{n}"><h2><span>{n}</span>　{o["name"]}</h2><p class="meta">{o["time"]}　／　{o["voice"]}　·　{o["detail"]}</p>{body_text(o)}<p class="pnext">{more}</p><p class="seealso"><b>互见</b>　{row}</p></article>'
    pages+=leaf(content,2+i//2)
(ROOT/"paper.html").write_text(doc("失物索引 · 纸本清点簿",pages,"paper.css"))

render_slips(ROOT,slips,objects,page_for,doc,header,footer)
