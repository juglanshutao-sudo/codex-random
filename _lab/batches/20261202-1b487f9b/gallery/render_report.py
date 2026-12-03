"""Render the delivery report for an ordinary static HTTP server. Requires Pandoc."""
import json
from html import escape
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
BATCH = HERE.parent
ROOT = BATCH.parents[2]
GITHUB = 'https://github.com/juglanshutao-sudo/codex-random'
topics = json.loads((BATCH / 'topics.json').read_text())
samples = {}
for topic in topics:
    directory = ROOT / topic['project_path']
    metadata = json.loads((directory / 'project.json').read_text())
    sample = directory / metadata['demo']
    if sample.suffix == '.txt':
        samples[sample] = 'gallery/' + topic['slot'] + '-sample.html'


def readable_link(match):
    link = match.group(1)
    if link.startswith(('#', 'https:', 'http:', 'mailto:')):
        return match.group()
    path = (BATCH / link).resolve()
    if path in samples:
        return 'href="' + samples[path] + '"'
    if path.suffix == '.md' or link.endswith('/'):
        kind = 'tree' if link.endswith('/') else 'blob'
        return f'href="{GITHUB}/{kind}/main/{escape(path.relative_to(ROOT).as_posix())}"'
    return match.group()


article = subprocess.check_output(['pandoc', '-f', 'gfm', '-t', 'html5', str(BATCH / 'report.md')], text=True)
article = re.sub(r'href="([^"]+)"', readable_link, article)
header = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>本批研发报告</title>
<link rel="stylesheet" href="gallery/style.css"><body class="reading">
<p><a href="index.html">返回作品</a> · <a href="report.md" download>保存 Markdown 原文</a></p>"""
(BATCH / 'report.html').write_text(header + '\n' + article + '\n</body></html>\n')
