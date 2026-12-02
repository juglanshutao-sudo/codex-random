"""Keyboard- and screen-reader-friendly linear edition with two linked paths."""
from html import escape as e

STYLE="""html{font:112%/1.85 system-ui,sans-serif;color:#17282b;background:#fff}
body{max-width:41rem;margin:auto;padding:1rem clamp(.7rem,4vw,2rem) 5rem}
a{color:#84311c;text-decoration:underline;text-underline-offset:.19em}
a:focus-visible,summary:focus-visible{outline:3px solid #823000;outline-offset:3px}
nav ul{display:flex;flex-wrap:wrap;gap:.35rem 1.4rem;padding:0;list-style:none}
section{margin-top:3.2rem}article{border-top:1px solid #a3ada9;margin:2rem 0;padding-top:.35rem}
h1,h2,h3{line-height:1.4}h1,h2{font-family:serif}summary{cursor:pointer}
@media print{nav,.skip{display:none}article{break-inside:avoid}}
"""
def html_edition(story, folder):
    v=story["voices"]
    parts=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>'+e(story["title"])+' · 无障碍阅读</title><style>'+STYLE+'</style><body>',
           '<a class="skip" href="#paths">跳至选读入口</a><header><h1>'+e(story["title"])+'</h1></header>',
           '<main><nav id="paths" aria-label="选读入口"><ul><li><a href="#N">从夜班封面读起</a></li><li><a href="#D">从清晨封面读起</a></li><li><a href="#join">到中央合页</a></li></ul></nav>']
    for index,side in enumerate(v):
        code=side["id"];other=v[1-index]
        parts.extend([f'<section id="{code}" aria-labelledby="{code}-name"><h2 id="{code}-name">{e(side["cover"])}</h2>',
                      '<p>'+e(side["name"])+'手记</p><p>'+e(side["opening"])+'</p><details><summary>封面图像说明</summary><p>'+e(side["cover_alt"])+'</p></details>'])
        for k,r in enumerate(side["pages"],1):
            parts.extend([f'<article id="{code}{k}"><h3>{e(r["time"])}　{e(r["title"])}</h3>',
                          '<p>'+e(r["body"])+'</p><p>物证 '+e(r["obj"])+'。'+e(r["caption"])+'</p>',
                          '<details><summary>图版说明 · '+e(r["title"])+'</summary><p>'+e(r["alt"])+'</p></details>'])
            if k<5:
                j=next(j for j,q in enumerate(other["pages"],1) if q["obj"]==r["obj"])
                parts.append(f'<p><a href="#{other["id"]}{j}">对读{e(other["name"])}的同件物证</a></p>')
            parts.append('</article>')
        parts.append(f'<nav aria-label="{side["name"]}读完后的去向"><ul><li><a href="#join">看中央合页</a></li><li><a href="#{other["id"]}">从{other["name"]}封面再读</a></li></ul></nav></section>')
    parts.extend(['<section id="join" aria-labelledby="joint"><h2 id="joint">中央合页 · 两端接合时</h2>',
                  '<p>四点十九分。窗外的手拉动绳圈，红绳穿过纸张中央的折痕，拉起窗内的铜牌，在搪瓷杯沿碰出一声“叮”。</p>'])
    for side in v:
        r=side["pages"][-1]
        parts.append(f'<h3>{side["name"]}　{r["title"]}</h3><p>{e(r["body"])}</p><p><a href="#{side["id"]}">回到{e(side["name"])}的封面</a>　<a href="#{side["id"]}5">重读这一侧的最后一页</a></p>')
    parts.append('</section></main></body></html>')
    (folder/"accessible.html").write_text('\n'.join(parts)+'\n')
