#!/usr/bin/env python3
"""Serve the batch gallery locally with browser support for ES modules."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from io import BytesIO
from urllib.parse import urlsplit
import html
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GALLERY = '/' + (HERE/'index.html').relative_to(ROOT).as_posix()


INLINE = re.compile(r"`([^`]+)`|!?\[([^\]]+)\]\(([^)]+)\)")


def inline(raw):
    parts = []
    pos = 0
    for match in INLINE.finditer(raw):
        parts.append(html.escape(raw[pos:match.start()]))
        code, label, target = match.groups()
        if code is not None:
            parts.append('<code>' + html.escape(code) + '</code>')
        elif urlsplit(target).scheme.lower() in ('', 'http', 'https'):
            parts.append('<a href="' + html.escape(target, quote=True) + '">' + html.escape(label) + '</a>')
        else:
            parts.append(html.escape(label))
        pos = match.end()
    return ''.join(parts) + html.escape(raw[pos:])


def markdown_view(path):
    parts = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>' + html.escape(path.name) + '</title>',
             '<style>body{max-width:900px;margin:2rem auto;padding:0 1rem;color:#232922;'
             'background:#f6f4ed;font:16px/1.6 system-ui}a{color:#205346}pre{overflow:auto;'
             'background:#fff;padding:1rem}table{border-collapse:collapse;display:block;overflow:auto}'
             'td{padding:.4rem;border:1px solid #bcbeb2;vertical-align:top}</style>',
             '<a href="' + GALLERY + '">返回作品目录</a>']
    fence, table = None, False
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if fence:
            if line.startswith(fence):
                parts.append('</code></pre>')
                fence = None
            else:
                parts.append(html.escape(line) + '\n')
            continue
        if line.startswith('|'):
            if not table:
                parts.append('<table>')
                table = True
            cells = line.strip().strip('|').split('|')
            if not all(re.fullmatch(r' *:?-+:? *', c) for c in cells):
                parts.append('<tr>' + ''.join('<td>' + inline(c.strip()) + '</td>' for c in cells) + '</tr>')
            continue
        if table:
            parts.append('</table>')
            table = False
        if line.startswith(("```", "~~~")):
            fence = line[:3]
            parts.append('<pre><code>')
        elif heading := re.match(r'^(#{1,6}) (.*)', line):
            tag = 'h' + str(len(heading[1]))
            parts.append(f'<{tag}>' + inline(heading[2]) + f'</{tag}>')
        elif line.strip():
            parts.append('<p>' + inline(line) + '</p>')
    if table:
        parts.append('</table>')
    if fence:
        parts.append('</code></pre>')
    return ''.join(parts).encode('utf-8')


class Handler(SimpleHTTPRequestHandler):
    def send_head(self):
        source = Path(self.translate_path(self.path))
        if source.suffix.lower() == '.md' and source.is_file():
            try:
                content = markdown_view(source)
            except (UnicodeError, OSError, ValueError):
                return super().send_head()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            return BytesIO(content)
        return super().send_head()

    def do_GET(self):
        if self.path == '/':
            self.send_response(302)
            self.send_header('Location', GALLERY)
            self.end_headers()
        else:
            super().do_GET()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=3000)
    options = parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1', options.port), partial(Handler, directory=ROOT)) as server:
        print(f'http://127.0.0.1:{server.server_port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
