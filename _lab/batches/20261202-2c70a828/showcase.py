"""Build an offline gallery from reviewed project metadata and actual artifacts."""
from html import escape
from pathlib import Path
from urllib.parse import quote
from gallery import CATEGORIES, HERE, ROOT, read

STYLE = """
:root{color-scheme:light;--paper:#f6f3eb;--ink:#203427;--rule:#c4c8b8;--accent:#853e28}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.6 'Source Sans 3','Noto Sans CJK SC',sans-serif}
main{max-width:1120px;margin:auto;padding:34px clamp(18px,5vw,68px) 72px}header{padding:20px 0 23px;border-bottom:3px solid var(--ink)}
h1,h2,h3{font-family:'STIX Two Text','Noto Serif CJK SC',serif;line-height:1.22}h1{font-size:clamp(2.15rem,5.3vw,4.7rem);margin:4px 0 12px;letter-spacing:-.04em}
header p{margin:4px 0}header small{color:var(--accent);font-family:monospace}nav,.links{display:flex;flex-wrap:wrap;gap:6px 18px}nav{border-bottom:1px solid var(--rule);padding:14px 0}
a{color:var(--ink);text-underline-offset:4px}a:hover,a:focus-visible,.primary{color:var(--accent)}:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
h2{font-size:1.65rem;margin:34px 0 8px}article{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);gap:25px;padding:20px 0;border-top:1px solid var(--rule)}
h3{font-size:1.5rem;margin:0 0 8px}article p{margin:6px 0 10px}img{display:block;max-width:100%;max-height:240px;object-fit:contain;object-position:left}
audio{width:100%;max-width:380px}code{display:block;background:#e9eadf;padding:8px 12px;overflow-wrap:anywhere;white-space:pre-wrap}
header code{display:inline;background:transparent;padding:0}details{margin:8px 0}summary{cursor:pointer;width:fit-content}footer{margin-top:36px;padding-top:12px;border-top:2px solid var(--ink)}@media(max-width:620px){article{grid-template-columns:1fr;gap:10px}img{max-height:225px}}
"""


def project_block(project, record):
    slot = project['slot']
    folder = ROOT / project['project_path']
    meta = read(folder / 'project.json')
    base = '../../../' + quote(project['project_path']) + '/'
    title = escape(meta['title'])
    demo = base + quote(meta['demo'])
    if (folder/'index.html').is_file():
        action = f'<a class="primary" href="{base}index.html">打开作品</a>'
    else:
        action = f'<a class="primary" href="{demo}">查看演示</a>'
    visual = ''
    if record.get('poster'):
        poster = base + quote(record['poster'])
        visual = f'<a href="{poster}"><img loading="lazy" src="{poster}" alt="{title}的运行画面或实验图"></a>'
    elif Path(meta['demo']).suffix in ('.wav','.ogg','.opus','.mp3'):
        visual = f'<audio controls preload="none" src="{demo}"></audio>'
    return (f'<article id="{slot}"><div><small>{slot} · {escape(meta["status"])}</small><h3>{title}</h3>{visual}</div>'
            f'<div><p>{escape(record["finding"])}</p><div class="links">{action}'
            f'<a href="{base}README.md">项目说明</a><a href="{base}{quote(meta["review"])}">独立评审</a></div>'
            f'<details><summary>运行命令</summary><code>cd {escape(project["project_path"])}\n{escape(meta["run"])}</code></details></div></article>')


def build():
    releases = read(HERE/'release.json')
    projects = read(HERE/'proposals.json')['candidates']
    lines = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
             '<title>作品与实验 · 20261202-2c70a828</title><style>'+STYLE+'</style><main>',
             '<header><small>20261202-2c70a828</small><h1>作品与实验</h1><p>浏览器作品可从本页打开。要在本机使用，先在仓库或解压目录运行 <code>python -m http.server 8000 --bind 127.0.0.1</code>。</p><p>在浏览器访问 <code>http://127.0.0.1:8000/_lab/batches/20261202-2c70a828/index.html</code>。各项目的命令请在对应项目目录中执行。</p></header>',
             '<nav aria-label="按类型浏览">']
    lines.extend(f'<a href="#group-{c}">{n}</a>' for c,n in CATEGORIES.items() if any(p['category']==c for p in projects))
    lines.append('</nav>')
    for code, name in CATEGORIES.items():
        group = [p for p in projects if p['category']==code]
        if group:
            lines.append(f'<section id="group-{code}"><h2>{name}</h2>')
            lines.extend(project_block(p,releases[p['slot']]) for p in group)
            lines.append('</section>')
    lines.append('<footer><a href="gallery.md">Markdown 版</a>　<a href="release.json">交付记录</a>　<a href="team.md">研发与审查归属</a></footer></main></html>')
    (HERE/'index.html').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':
    build()
