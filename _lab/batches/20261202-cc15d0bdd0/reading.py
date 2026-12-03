"""Readable offline Markdown with navigable references, including a stdlib fallback."""
from html import escape
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import quote, urlsplit

CSS = """body{max-width:68rem;margin:auto;padding:1rem 4vw 3rem;font:17px/1.7 system-ui,sans-serif;color:#1c2a26;background:#f5f3ec}
a{color:#175744} nav{display:flex;flex-wrap:wrap;gap:1.5rem;border-bottom:1px solid #8f9e92;padding-bottom:.8rem}
img{max-width:100%;height:auto}pre{overflow:auto;padding:.75rem;background:#e6ebdf}
table{border-collapse:collapse;display:block;overflow-x:auto}td,th{padding:.4rem .6rem;border:1px solid #a5afa6;text-align:left}
code{overflow-wrap:anywhere}.plain{white-space:pre-wrap;overflow-wrap:anywhere;background:transparent}"""


def wrap(title, body, links):
    navigation = ' '.join(f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'
                          for href, label in links)
    return (f'<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(title)}</title><style>{CSS}</style>'
            f'<nav>{navigation}</nav><main>{body}</main></html>').encode()


def linkified_text(source):
    # Preserve every original line if a full Markdown renderer is unavailable.
    pattern = re.compile(r'!?\[([^]\n]+)\]\(([^\s()]+)\)')
    chunks = []
    pos = 0
    for match in pattern.finditer(source):
        url = match.group(2)
        if urlsplit(url).scheme not in ('', 'http', 'https'):
            continue
        chunks.append(escape(source[pos:match.start()]))
        chunks.append(f'<a href="{escape(url, quote=True)}">{escape(match.group(1))}</a>')
        pos = match.end()
    chunks.append(escape(source[pos:]))
    return '<pre class="plain">' + ''.join(chunks) + '</pre>'


def markdown(path, exhibit):
    source = path.read_text(encoding='utf-8')
    renderer = shutil.which('pandoc')
    if renderer:
        rendered = subprocess.run([renderer,'--from=gfm-raw_html','--to=html5'],
                                  input=source, text=True, capture_output=True, timeout=12)
    if renderer and rendered.returncode == 0:
        body = rendered.stdout
    else:
        body = linkified_text(source)
    return wrap(path.name, body, [(exhibit, '作品实验册'), ('./?files=1','同目录源码与证据'),
                                  ('?raw=1','原始 Markdown')])


def review_directory(path, exhibit):
    files = sorted(path.glob('*.md'), key=lambda p: ('final' not in p.stem, p.name))
    links = ''.join(f'<li><a href="{quote(p.name)}">{escape(p.stem)}</a></li>' for p in files)
    return wrap(path.name + ' 独立评审', f'<h1>{escape(path.name)} 独立评审</h1><ul>{links}</ul>',
                [(exhibit,'作品实验册'),('../../README.md','批次报告')])
