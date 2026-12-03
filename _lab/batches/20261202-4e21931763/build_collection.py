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


PREVIEWS = {
    'P01': 'evidence/desktop.png', 'P03': 'evidence/centers.png',
    'P04': 'evidence/desktop.png', 'P05': 'evidence/hand-plate.png',
    'P06': 'evidence/handoff-print.png', 'P07': 'evidence/desktop.png',
    'P08': 'evidence/revision-desktop.png', 'P09': 'evidence/debrief.png',
    'P11': 'evidence/v3/shoulder.png', 'P12': 'evidence/three-windows.jpg',
    'P14': 'evidence/strategy.png', 'P15': 'evidence/print.png',
}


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
        preview = folder / PREVIEWS[slot] if slot in PREVIEWS else None
        media = ''
        if preview and preview.is_file():
            framing = 'preview screen' if preview.stem in {'desktop', 'shoulder'} else 'preview'
            media = (f'<a class="{framing}" href="{link(preview)}" aria-label="查看{escape(p["title"])}原图">'
                     f'<img src="{link(preview)}" alt="{escape(p["title"])}作品图版" loading="lazy"></a>')
        elif slot == 'P10':
            sound = folder / 'recording' / 'night-shift.mp3'
            media = f'<audio controls preload="none" aria-label="播放三幕原曲" src="{link(sound)}"></audio>'
        elif demo.suffix.lower() in {'.mp3', '.wav', '.flac'}:
            media = f'<audio controls preload="none" src="{link(demo)}"></audio>'
        elif slot == 'P02' and demo.suffix.lower() == '.json':
            replay = json.loads(demo.read_text())
            example = ['请求    写入前 → 写入后    翻位数']
            for step in replay['steps'][:5]:
                after = step.get('after') or '—'
                example.append(f"  {step['request']}      {step['before']} → {after}        {step.get('flips', '—')}")
            media = '<pre aria-label="前三位存储页的回放">' + escape('\n'.join(example)) + '</pre>'
        elif demo.suffix.lower() in {'.txt', '.json'}:
            excerpt = '\n'.join(demo.read_text().splitlines()[:8])
            media = f'<pre aria-label="演示输出节选">{escape(excerpt)}</pre>'
        sections.append(f'''<article data-cat="{escape(category)}" id="{slot.lower()}">
  <header><span>{slot}</span><span>{escape(CATEGORIES[category])}</span></header>
  <h2>{escape(p['title'])}</h2>{media}<p>{escape(text)}</p>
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
