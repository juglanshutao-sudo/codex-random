"""Regenerate this batch's local exhibition from its checked-in project records."""
import html
import json
import sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = {'A':'声音与交互', 'B':'游戏', 'C':'实用软件', 'D':'创作工具', 'F':'工程研究', 'G':'基础系统'}
BASE = '../../../'


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def link(directory, path, title):
    if not isinstance(path, str) or not path or not (directory / path).exists():
        return ''
    relative = (directory / path).resolve().relative_to(ROOT)
    return '<a href="' + BASE + quote(relative.as_posix()) + '">' + html.escape(title) + '</a>'


def render():
    claims = read(HERE / 'registration.json')['remote_readback']
    entries = []
    for slot, _, _, dirname, _ in claims:
        directory = ROOT / dirname
        meta = directory / 'project.json'
        if not meta.is_file():
            continue
        project = read(meta)
        title = project.get('title') or project.get('name')
        description = project.get('core_mechanism') or project.get('summary')
        category = project['category']
        demo = project.get('demo')
        links = [link(directory, 'index.html', '打开作品'), link(directory, demo, '查看演示'),
                 link(directory, 'README.md', '使用说明'), link(directory, project.get('review'), '审查')]
        links.append('<a href="https://github.com/juglanshutao-sudo/codex-random/tree/main/' + quote(dirname) + '">GitHub 源码</a>')
        run = html.escape(str(project.get('run') or '见项目说明'))
        if demo == 'index.html':
            links[1] = ''
        entries.append(f'<article data-category="{html.escape(category)}"><div class="slot">{slot}</div>'
                       f'<div class="work"><h2>{html.escape(title)}</h2><p>{html.escape(description)}</p>'
                       f'<details><summary>本地运行</summary><code>{run}</code></details>'
                       f'<nav aria-label="{slot} 入口">{"".join(links)}</nav></div><div class="kind">'
                       f'{html.escape(CATEGORIES.get(category,category))}<small>{html.escape(project["status"])}</small></div></article>')
    filters = ['<button type="button" data-cat="" aria-pressed="true">全部</button>']
    for key, label in CATEGORIES.items():
        if any(f'data-category="{key}"' in entry for entry in entries):
            filters.append(f'<button type="button" data-cat="{key}" aria-pressed="false">{label}</button>')
    return (HERE / 'gallery-template.html').read_text(encoding='utf8').replace('{{filters}}',''.join(filters)).replace('{{entries}}','\n'.join(entries)).replace('{{count}}',str(len(entries)))


if __name__ == '__main__':
    target = HERE / 'index.html'
    result = render()
    if sys.argv[1:] == ['--check']:
        if not target.is_file() or target.read_text(encoding='utf8') != result:
            raise SystemExit('展页与项目元数据不同步')
    elif sys.argv[1:]:
        raise SystemExit('usage: python gallery.py [--check]')
    else:
        target.write_text(result,encoding='utf8')
