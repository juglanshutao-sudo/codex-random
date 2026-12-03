"""Build this batch's offline exhibition from the registered project directories."""
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GROUPS = {"F": "实验与工程", "C": "实用软件", "B": "游戏", "A": "视觉作品", "D": "创作工具", "G": "基础系统", "E": "AI 工作流"}
GITHUB = "https://github.com/juglanshutao-sudo/codex-random/tree/"
REGISTRATION = json.loads((HERE / "registration.json").read_text())
STYLES = """
:root{color-scheme:light;--ink:#202624;--dim:#49554f;--paper:#f7f7ef;--rule:#bfc9bc;--accent:#175c48}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 system-ui,"Noto Sans CJK SC",sans-serif}
main{max-width:77rem;margin:auto;padding:clamp(1.1rem,4vw,4.6rem)}header{padding:1rem 0 2rem;border-bottom:3px solid var(--ink)}
h1,h2,h3,p{margin:0}h1{font-size:clamp(2.1rem,5vw,4.1rem);letter-spacing:-.04em;line-height:1.18}header p{margin-top:.7rem;color:var(--dim)}
.picks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1.25rem;margin:1.2rem 0 2rem}.picks a{display:block;text-decoration:none}.picks a:hover b{text-decoration:underline}.picks img{display:block;width:100%;aspect-ratio:1.85;object-fit:cover;object-position:top;border:1px solid var(--rule);background:white}.picks b{display:block;margin:.35rem 0 .1rem;font-size:1.1rem}.picks span{display:block;color:var(--dim);font-size:.93rem}.run{display:block;white-space:normal;margin-top:.35rem;color:var(--dim)}
@media(max-width:640px){.picks{grid-template-columns:1fr;gap:1.25rem}.picks img{aspect-ratio:2.25}}
nav{display:flex;gap:.4rem 1.3rem;flex-wrap:wrap;padding:1rem 0}a{color:var(--accent);text-underline-offset:.22em}
a:focus-visible{outline:3px solid var(--accent);outline-offset:4px}h2{padding-top:1.8rem;font-size:1.4rem}
article{display:grid;grid-template-columns:minmax(14rem,1fr) minmax(0,1.5fr);gap:.5rem 2rem;padding:1.1rem 0;border-top:1px solid var(--rule)}
article h3{font-size:1.14rem}article small{color:var(--dim)}article p{margin-bottom:.3rem}article a{margin-right:1.1rem}
code{font: .83rem/1.45 ui-monospace,monospace;overflow-wrap:anywhere}section h2{margin-bottom:.6rem}
footer{margin-top:2.5rem;padding-top:1rem;border-top:2px solid var(--ink)}footer a{margin-right:1.5rem}
@media(max-width:640px){article{grid-template-columns:1fr}main{padding:1rem}nav{gap:.45rem .9rem}article a{display:inline-block;padding:.25rem 0}}
"""
def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'

def project_card(slot, row, directory):
    meta_path = directory / 'project.json'
    if not meta_path.is_file():
        return ''
    meta = json.loads(meta_path.read_text())
    prefix = '../../../' + quote(directory.name) + '/'
    remote = GITHUB + 'main/' + quote(directory.name) + '/'
    links = []
    for key, label in (('demo', '体验或样例'), ('review', '审查记录')):
        target = meta.get(key)
        if isinstance(target, str) and (directory / target).is_file():
            href = remote if target.endswith('.md') else prefix
            links.append(link(href + quote(target), label))
    links.append(link(remote + 'README.md', '源码与运行说明'))
    return (f'<article><div><h3>{escape(meta.get("title") or row["title"])}</h3>'
            f'<small>{escape(slot)} · {escape(meta.get("status", ""))}</small></div>'
            f'<div><p>{escape(row["action"])}</p>{" ".join(links)}'
            f'<code class="run">{escape(meta["run"])}</code></div></article>')

def highlights():
    exhibits = [
        ('P09', 'evidence/v3-desktop.png', 'index.html', '合队之线', '在残局里走一步，看对手有哪些应手。'),
        ('P08', 'evidence/v3-comparison-desktop.png', 'examples/madison-comparison/comparison.html', '测站无冻期年历', '对比三个试种日期，再追查某一年的逐日低温。'),
        ('P10', 'evidence/example-act2.png', 'index.html', '灯下少一色', '拖动三盏灯，留下自己的剪影剧照。'),
    ]
    cards = []
    for slot, photo, target, title, instruction in exhibits:
        prefix = '../../../' + quote(REGISTRATION['slots'][slot]) + '/'
        assert (ROOT / REGISTRATION['slots'][slot] / photo).is_file()
        cards.append(f'<a href="{prefix}{target}"><img src="{prefix}{photo}" alt=""><b>{title}</b><span>{instruction}</span></a>')
    return '<section aria-label="推荐体验" class="picks">' + ''.join(cards) + '</section>'

def main():
    rows = {s['slot']:s for s in json.loads((HERE/'selection.json').read_text())}
    parts, nav = [], []
    for cat, label in GROUPS.items():
        cards = ''.join(project_card(slot, rows[slot], ROOT/path)
                        for slot, path in REGISTRATION['slots'].items() if rows[slot]['category']==cat)
        if cards:
            nav.append(link('#'+cat,label))
            parts.append(f'<section id="{cat}"><h2>{escape(label)}</h2>{cards}</section>')
    output = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
              '<meta name="viewport" content="width=device-width,initial-scale=1">'
              '<title>实验室作品 · 20261202-1a2cc08d37</title><style>'+STYLES+'</style><main>'
              '<header><h1>实验室作品</h1><p>批次 20261202-1a2cc08d37</p></header>'
              + highlights()+'<nav aria-label="按类别浏览">'+' '.join(nav)+'</nav>'+''.join(parts)+
              '<footer>'+link(GITHUB+'main/_lab/batches/20261202-1a2cc08d37/report.md','批次交付报告')+
              link(GITHUB+'main/_lab/catalog/README.md','全仓作品索引')+'</footer></main></html>\n')
    (HERE/'index.html').write_text(output, encoding='utf-8')
if __name__ == '__main__':
    main()
