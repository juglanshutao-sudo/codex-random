"""Rebuild the offline batch exhibition from its sixteen source records."""
import html
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = dict(A='交互艺术', B='游戏', C='实用软件', D='创作工具', E='AI 工作流', F='工程与科研', G='基础系统')
VISUAL = {10: 'evidence/desktop.png', 15: 'evidence/desktop.png', 16: 'evidence/desktop.png'}
esc = html.escape


def records():
    found = []
    for path in ROOT.glob('*--fen--p*/project.json'):
        record = json.loads(path.read_text())
        if record.get('batch_id') == HERE.name:
            found.append(record)
    return sorted(found, key=lambda r: r['slot'])


def render(items):
    figures, rows = [], []
    for item in items:
        slot = int(item['slot'][1:])
        url = '../../../' + quote(item['directory']) + '/'
        demo = url + quote(item.get('demo', 'README.md'))
        title = item['title'].split(' · ')[0]
        if slot in VISUAL:
            figures.append(f'<a class="feature" href="{url}index.html"><img src="{url}{VISUAL[slot]}" alt="{esc(title)}的实际运行画面"><span>{esc(title)} <b aria-hidden="true">↗</b></span></a>')
        review = ''
        if item.get('review'):
            review = f'<a href="{url}{quote(item["review"])}">独立复验</a>'
        tag = CATEGORIES[item['category']]
        rows.append(f"""<article data-category="{esc(tag)}">
<div><small>{esc(item['slot'])}　/　{esc(tag)}</small><h2>{esc(title)}</h2></div>
<div><p>{esc(item['core_mechanism'])}</p><code>cd {esc(item["directory"])}<br>{esc(item["run"])}</code></div>
<div><small>{esc(item['status'])}</small><nav><a href="{demo}">体验或样本</a><a href="{url}README.md">源码说明</a>{review}</nav></div>
</article>""")
    choices = ''.join(f'<option>{v}</option>' for v in CATEGORIES.values())
    return TEMPLATE.replace('<!-- FEATURES -->', ''.join(figures)).replace('<!-- ROWS -->', '\n'.join(rows)).replace('<!-- OPTIONS -->', choices)


TEMPLATE = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fen 实验室 · 作品目录</title><style>
*{box-sizing:border-box}body{margin:0;color:#232922;background:#f6f4ed;font:16px/1.55 "Noto Sans CJK SC",Arial,sans-serif}main{max-width:1232px;margin:auto;padding:30px clamp(18px,4vw,52px) 55px}header{border-top:5px solid #244d42;display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:22px 0}h1,h2,.feature span{font-family:"Noto Serif CJK SC",Georgia,serif}h1{font-size:clamp(28px,4vw,48px);letter-spacing:-.04em;margin:0}header a,nav a{color:#205346;text-underline-offset:4px}.feature{color:inherit;text-decoration:none;min-width:0}.feature img{width:100%;aspect-ratio:1.58;object-fit:cover;object-position:top;border:1px solid #b8b7a6;display:block}.features{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}.feature span{display:flex;justify-content:space-between;padding:8px 0;font-size:20px}.feature b{font:inherit;color:#45665b}.filters{display:flex;align-items:end;flex-wrap:wrap;gap:12px;margin:26px 0 12px}.filters label{display:grid;gap:2px;font-size:13px}input,select{background:#fffef9;color:#1f2924;border:1px solid #969a8c;border-radius:3px;padding:9px;font:inherit}input{width:min(80vw,330px)}output{color:#566356;font-size:14px;padding:8px 0}article{display:grid;grid-template-columns:1fr 1.85fr 1fr;gap:20px;padding:20px 0;border-top:1px solid #bcbeb2}article[hidden]{display:none}h2{margin:4px 0 0;font-size:23px}small{color:#4a5c50}p{margin:0 0 6px}code{font:12px/1.4 monospace;overflow-wrap:anywhere;color:#566458}nav{display:flex;gap:10px;flex-wrap:wrap;margin-top:7px;font-size:14px}:focus-visible{outline:3px solid #946536;outline-offset:3px}
@media(max-width:680px){header{padding:14px 0}.features{gap:7px}.feature img{aspect-ratio:1.2}.feature span{font:600 13px/1.4 sans-serif}.feature b{display:none}article{grid-template-columns:1fr;gap:6px}.filters{margin-top:18px}.filters label:first-child{flex:1}input{width:100%}output{padding:0}h2{font-size:21px}}
</style></head><body><main><header><h1>Fen 实验室作品目录</h1><a href="report.md">批次报告</a></header>
<p id="local" hidden>在解压目录运行 <code>python3 start.py</code>，然后打开终端显示的本地地址，即可体验全部交互作品。</p>
<section class="features" aria-label="打开交互作品"><!-- FEATURES --></section>
<section class="filters" aria-label="筛选项目"><label>按名称或机制搜索<input id="query" type="search" placeholder="例如：时间、压缩、循环"></label><label>类别<select id="kind"><option>全部</option><!-- OPTIONS --></select></label><output aria-live="polite" id="count"></output></section>
<section aria-label="项目"><!-- ROWS --></section></main><script>
document.querySelector('#local').hidden=location.protocol!=='file:';
const query=document.querySelector('#query'),kind=document.querySelector('#kind'),count=document.querySelector('#count');
function filter(){let visible=0;for(const row of document.querySelectorAll('article')){row.hidden=(kind.value!=='全部'&&row.dataset.category!==kind.value)||!row.textContent.toLowerCase().includes(query.value.trim().toLowerCase());if(!row.hidden)visible++}count.textContent=visible+' 个项目'}
query.addEventListener('input',filter);kind.addEventListener('change',filter);filter();
</script></body></html>
"""

if __name__ == '__main__':
    (HERE/'index.html').write_text(render(records()), encoding='utf-8')
