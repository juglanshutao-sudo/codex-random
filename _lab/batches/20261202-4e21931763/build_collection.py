"""Build the portable batch shelf from its project metadata; no dependencies."""
import html
import json
import os
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
CATEGORIES = {'A': '视觉与声音', 'B': '游戏', 'C': '实用软件', 'D': '创作工具',
              'E': 'AI 工作流', 'F': '工程与科研', 'G': '基础系统'}


def escape(value):
    return html.escape(str(value), quote=True)


def link(file):
    return escape(os.path.relpath(file, HERE))


def build():
    candidates = json.loads((HERE / 'candidates.json').read_text())
    sections = []
    present = set()
    for record in candidates:
        slot = record.get('slot')
        if not slot:
            continue
        folder = ROOT / f"{record['slug']}--4e21931763--{slot.lower()}"
        meta = folder / 'project.json'
        if not meta.exists():
            continue
        p = json.loads(meta.read_text())
        category = p['category']
        present.add(category)
        demo = folder / p['demo']
        review = folder / p['review']
        run = p['run']
        if not isinstance(run, str):
            run = json.dumps(run, ensure_ascii=False)
        readme = folder / 'README.md'
        text = p.get('summary') or record['purpose']
        target = demo.suffix.lower()
        verb = {'.html':'打开体验', '.pdf':'打开印刷版', '.svg':'查看图版',
                '.png':'查看图版', '.mp3':'播放作品', '.flac':'播放作品',
                '.wav':'播放作品', '.json':'查看演示数据', '.csv':'查看演示数据'}.get(target,'打开演示')
        sections.append(f'''<article data-cat="{escape(category)}" id="{slot.lower()}">
  <header><span>{slot}</span><span>{escape(CATEGORIES[category])}</span></header>
  <h2>{escape(p['title'])}</h2><p>{escape(text)}</p>
  <p class="mechanism">{escape(p['core_mechanism'])}</p>
  <nav aria-label="{escape(p['title'])}"><a class="demo" href="{link(demo)}">{verb} ↗</a>
  <a href="{link(readme)}">说明与源码</a><a href="{link(review)}">评审</a></nav>
  <details><summary>运行方法</summary><code>cd {escape(folder.name)}<br>{escape(run)}</code></details>
  <small>{escape(p['status'])} · {escape(p['version'])}</small>
</article>''')
    buttons = ['<button data-cat="*" aria-pressed="true">全部</button>']
    buttons += [f'<button data-cat="{c}" aria-pressed="false">{CATEGORIES[c]}</button>'
                for c in CATEGORIES if c in present]
    template = Template((HERE/'collection.template').read_text())
    (HERE/'index.html').write_text(template.substitute(cards='\n'.join(sections),
                            buttons='\n'.join(buttons), batch=BATCH, count=len(sections)))


if __name__ == '__main__':
    build()
