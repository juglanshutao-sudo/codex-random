"""Generate the three static diptychs and their print master."""
from html import escape
from pathlib import Path

def render_slips(root, slips, objects, page_for, doc, header, footer):
    out=root/"slips"
    out.mkdir(exist_ok=True)
    def testimonies(s,screen):
        cells=[]
        for n,p in zip(s["objects"],s["paragraphs"]):
            o=objects[n]
            locator=f'{n}　／　原册 p{page_for(n)}'
            cue=f'<a class="readoriginal" href="../objects/{n}.html">翻回原件 ↗</a>' if screen else ""
            cells.append(f'<article class="deposition"><small>{locator}</small><h2>{o["name"]}</h2><p class="voice">{o["time"]}　{o["voice"]}</p><blockquote>{escape(o["body"][p])}</blockquote>{cue}</article>')
        return '<div class="diptych">'+''.join(cells)+'</div>'
    leaves=[]
    for i,s in enumerate(slips,1):
        title=f'<p class="slip-label">失物索引　／　对读纸签 {i:02d}</p><h1>{s["name"]}</h1>'
        prompt=f'<p class="slip-question">{s["prompt"]}</p>'
        trail=''.join(f'<a href="{t["id"]}.html"'+(' aria-current="page"' if t==s else '')+f'>{t["name"]}</a>' for t in slips)
        annotation=f'''<div class="annotation"><label for="pencil">我的疑问</label><p class="hint" id="save-state" role="status">请在打印后手写批注。</p><textarea hidden id="pencil" maxlength="120" data-key="{s['id']}" aria-describedby="save-state"></textarea><div class="paper-note" aria-hidden="true"></div></div>'''
        buttons='<div class="print-tools"><button id="print-one" hidden>打印这张纸签</button><a href="../slips.pdf">三张空白纸签 PDF ↗</a></div>'
        content=f'<main id="main" class="collation"><nav class="slip-switch" aria-label="选择纸签">{trail}</nav>{title}{prompt}{testimonies(s,True)}{annotation}{buttons}</main>'
        frame=doc(f'{s["name"]} · 对读纸签',header("../")+content+footer("../"),"../style.css")
        frame=frame.replace("</head>",'<link rel="stylesheet" href="../slips.css"><script src="../pencil.js" defer></script></head>')
        (out/f'{s["id"]}.html').write_text(frame)
        leaves.append(f'<main class="collation sheet">{title}{prompt}{testimonies(s,False)}<div class="annotation"><strong>我的疑问</strong><div class="paper-note"></div></div></main>')
    master=doc("失物索引 · 三张对读纸签",''.join(leaves),"style.css").replace("</head>",'<link rel="stylesheet" href="slips.css"></head>')
    (root/"slips-print.html").write_text(master)
