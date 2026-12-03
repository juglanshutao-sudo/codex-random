"""Rebuild this batch's Markdown gallery from the sixteen project records."""
import argparse
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def render():
    records = json.loads((HERE / 'scope.json').read_text())
    text = [
        '# 自主研发实验室 · 20261202-d79ca99cb0', '',
        '各入口按槽位和用途排列。能直接运行的命令均从相应项目目录执行。',
        '', '[交付与研究结论](DELIVERY.md) · [选题与查重](discovery.md) · [登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/d0028e907100e97f7d1fdf8cae7a4accfa9d091e) · [全仓分类索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)',
        '', '| 项目 | 类别与机制 | 实际状态 | 体验、运行与审查 |',
        '|---|---|---|---|',
    ]
    for item in records:
        directory = item['project_path']
        meta = json.loads((ROOT / directory / 'project.json').read_text())
        assert item['project_id'] == meta['project_id']
        prefix = '../../../' + directory + '/'
        links = []
        for field, title in [('demo', '演示'), ('review', '审查')]:
            if meta.get(field):
                link = ROOT / directory / meta[field]
                if not link.exists():
                    raise ValueError(f'{directory}: missing {meta[field]}')
                links.append(f'[{title}]({prefix}{meta[field]})')
        if meta.get('run'):
            links.append(f"`{meta['run']}`")
        text.append(f"| [{item['slot']} · {meta['title']}]({prefix}) | {meta['category']} · {meta['core_mechanism']} | {meta['status']} | {' · '.join(links)} |")
    return '\n'.join(text) + '\n'


def render_html():
    scope = json.loads((HERE / 'scope.json').read_text())
    categories = dict(A='视觉与声音', B='游戏', C='实用软件', D='创作工具', F='工程与科研', G='基础系统')
    options = [f'<option value="{key}">{label}</option>' for key, label in categories.items()]
    rows = []
    for item in scope:
        folder = item['project_path']
        record = json.loads((ROOT / folder / 'project.json').read_text())
        prefix = '../../../' + folder + '/'
        links = []
        for field, label in [('demo', '体验与演示'), ('review', '独立审查')]:
            if record.get(field):
                links.append(f'<a href="{escape(prefix + record[field])}">{label}</a>')
        if (ROOT / folder / 'README.md').exists() and record.get('run'):
            links.append(f'<a href="{escape(prefix)}README.md">运行说明</a>')
        run = f'<code class="run">{escape(record["run"])}</code>' if record.get('run') else ''
        preview = ''
        if record.get('preview'):
            image_url = escape(prefix + record['preview'])
            dest = escape(prefix + (record.get('demo') or record['preview']))
            preview = (f'<a class="thumb" href="{dest}"><img src="{image_url}" loading="lazy" '
                       f'alt="{escape(record["title"])}演示画面"></a>')
        if str(record.get('demo', '')).lower().endswith(('.ogg', '.opus', '.mp3', '.wav', '.flac')):
            links.append(f'<audio controls preload="none" aria-label="试听" src="{escape(prefix + record["demo"])}"></audio>')
        verdict = record.get('research_result')
        result = f'<p class="result">研究结论 · {escape(verdict)}</p>' if verdict else ''
        key = record['category']
        rows.append(f'<article data-category="{key}"><span class="slot">{item["slot"]}</span><div>'
                    f'<h2>{escape(record["title"])}</h2><p>{escape(record["core_mechanism"])}</p>'
                    f'{result}<nav class="links">{"".join(links)}</nav>{run}</div>'
                    f'<div class="state">{preview}<strong>{categories[key]}</strong>{escape(record["status"])}</div></article>')
    return (HERE / 'gallery-template.html').read_text().replace('@@OPTIONS@@', ''.join(options)).replace('@@ROWS@@', '\n'.join(rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for name, content in [('README.md', render()), ('index.html', render_html())]:
        output = HERE / name
        if args.check:
            if output.read_text() != content:
                raise SystemExit(f'Batch gallery needs rebuilding: {name}')
        else:
            output.write_text(content)
