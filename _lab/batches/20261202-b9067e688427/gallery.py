"""Build this batch's portable exhibition from its sixteen canonical records."""
import argparse
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GROUPS = {'A':'视觉与交互', 'B':'游戏', 'C':'实用软件', 'D':'创作工具',
          'E':'AI 应用','F':'研究','G':'基础系统'}


def local(directory, path):
    return '../../../' + quote(directory + '/' + path, safe='/')


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def render():
    rows, categories = [], set()
    for file in sorted((HERE/'briefs').glob('P??.json')):
        brief = json.loads(file.read_text())
        folder = brief['directory']
        directory = ROOT/folder
        meta_file = directory/'project.json'
        if not meta_file.exists():
            continue
        meta = json.loads(meta_file.read_text())
        category = meta['category']
        categories.add(category)
        entry = 'index.html' if (directory/'index.html').is_file() else meta['demo']
        action = '打开作品' if entry.endswith('html') else '查看演示'
        if brief['slot'] == 'P10':
            entry, action = 'print/field-book.pdf', '打开寻章册'
        elif entry.endswith('.pdf'):
            action = '打开读本'
        elif entry.endswith('.mp4'):
            action = '播放影片'
        links = [link(local(folder, entry), action),
                 link('https://github.com/juglanshutao-sudo/codex-random/tree/main/' + quote(folder), '源码')]
        run = ('<details><summary>运行方法</summary><p>在项目目录执行</p>'
               f'<code>{escape(meta["run"])}</code> · {link(local(folder, "README.md"), "完整说明")}</details>')
        if meta.get('review'):
            links.append(link(local(folder,meta['review']), '评审'))
        name = escape(brief['title'])
        ident = escape(brief['slot'])
        status = escape(meta['status'])
        desc = escape(brief['goal'])
        rows.append(f'<article data-type="{category}"><div class="slot">{ident}<span>{GROUPS[category]}</span></div>'
                    f'<div class="work"><h2>{name}</h2><p>{desc}</p></div><div class="actions">'
                    f'<span class="state">{status}</span><nav aria-label="{ident} 入口">{" ".join(links)}</nav>{run}</div></article>')
    opts = ''.join(f'<option value="{k}">{GROUPS[k]}</option>' for k in GROUPS if k in categories)
    return (HERE/'gallery-template.html').read_text().replace('<!--PROJECTS-->','\n'.join(rows)).replace(
        '<!--OPTIONS-->',opts).replace('<!--COUNT-->',str(len(rows)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    target = HERE/'gallery.html'
    result = render()
    if args.check:
        if not target.exists() or target.read_text() != result:
            raise SystemExit('gallery.html is stale')
    else:
        target.write_text(result)
