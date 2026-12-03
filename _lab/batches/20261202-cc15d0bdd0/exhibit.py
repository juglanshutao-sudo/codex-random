"""Generate the portable exhibit from this batch's verified project metadata."""
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
NAMES = {'A': '视觉与交互', 'B': '游戏', 'C': '实用软件', 'D': '创作工具',
         'E': 'AI 工作流', 'F': '工程与科研', 'G': '基础系统'}


def link(path, title):
    return f'<a href="{escape(quote(path, safe="/.-"))}">{escape(title)}</a>'


def panel(meta):
    p = ROOT / meta['project_path']
    prefix = '../../../' + p.name + '/'
    example = meta.get('demo', 'README.md')
    media = meta.get('preview_asset', example)
    asset = p / media
    if not (p / example).is_file() or not asset.is_file():
        raise ValueError(f"{p.name} has a missing exhibit asset")
    src = escape(quote(prefix + media, safe='/.-'))
    if asset.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'):
        preview = f'<a class="plate" href="{src}"><img loading="lazy" src="{src}" alt="{escape(meta["title"])}的实验结果或实际运行画面"></a>'
    elif asset.suffix.lower() in ('.wav', '.mp3', '.ogg'):
        preview = f'<audio controls preload="none" src="{src}" aria-label="试听{escape(meta["title"])}"></audio>'
    else:
        preview = ''
    excerpt = meta.get('result', '')
    finding = f'<p class="finding">{escape(excerpt)}</p>' if excerpt else ''
    evidence = prefix + meta.get('review', 'README.md')
    entry = prefix + example
    if asset.suffix.lower() not in ('.wav', '.mp3', '.ogg') and Path(example).suffix == '.wav':
        preview += f'<audio controls preload="none" src="{escape(quote(entry))}" aria-label="试听{escape(meta["title"])}"></audio>'
    more = ''.join(link(prefix + name, label) for label, name in meta.get('supplementary_demos', []))
    game_link = '<a href="/table/" id="play-game" hidden>进入词局</a>' if meta['slot'] == 'P09' else ''
    return f'''<article id="{escape(meta['slot'])}" data-category="{escape(meta['category'])}">
<header><span>{escape(meta['slot'])} / {NAMES[meta['category']]}</span><span>{escape(meta['status'])}</span></header>
<h2>{escape(meta['title'])}</h2>
<p class="intro">{escape(meta['purpose'])}</p>
{preview}{finding}
<details><summary>机制与运行命令</summary><p>{escape(meta['core_mechanism'])}</p><pre><code>{escape(meta.get('run','见项目说明'))}</code></pre></details>
<nav aria-label="{escape(meta['title'])}的入口">{game_link}{link(entry,'体验或演示')}{more}{link(prefix+'README.md','说明与源码')}{link(evidence,'独立审查')}</nav>
</article>'''

def render():
    entries = []
    for f in ROOT.glob('*--cc15d0bdd0--p??/project.json'):
        m = json.loads(f.read_text())
        if m.get('batch_id') == BATCH:
            entries.append(m)
    entries.sort(key=lambda m: m['slot'])
    cats = sorted({m['category'] for m in entries})
    options = ''.join(f'<option value="{c}">{NAMES[c]}</option>' for c in cats)
    template = (HERE / 'exhibit-template.html').read_text()
    return (template.replace('@@OPTIONS@@', options)
            .replace('@@COUNT@@', str(len(entries)))
            .replace('@@PANELS@@', '\n'.join(panel(m) for m in entries)))

if __name__ == '__main__':
    (HERE / 'exhibit.html').write_text(render())
