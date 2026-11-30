"""Pack the working studio into one portable HTML file using the standard library."""
from base64 import b64encode
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import argparse
import re

ROOT = Path(__file__).resolve().parents[1]


def build():
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    scripts = []

    def embed_css(match):
        css = (ROOT / match[1]).read_text(encoding='utf-8')
        def embed_picture(url):
            image = (ROOT / url[1]).read_bytes()
            return f'url("data:image/webp;base64,{b64encode(image).decode("ascii")}")'
        css = re.sub(r'url\("\./([^"]+\.webp)"\)', embed_picture, css)
        return f'<style>\n{css}</style>'

    def collect_script(match):
        source = (ROOT / match[1]).read_text(encoding='utf-8')
        if '</script' in source.lower():
            raise ValueError(f'Unexpected closing script tag in {match[1]}')
        scripts.append(f'<script>\n{source}</script>')
        return ''

    html = re.sub(r'<link rel="stylesheet" href="\./([^"]+)">', embed_css, html)
    html = re.sub(r'<script defer src="\./([^"]+)"></script>', collect_script, html)
    if not scripts:
        raise ValueError('No scripts found in index.html')
    return html.replace('</body>', '\n'.join(scripts) + '\n</body>')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html', type=Path, help='also write the standalone HTML to this path')
    args = parser.parse_args()
    html = build().encode('utf-8')
    entry = ZipInfo('punch-tape.html', (2026, 1, 1, 0, 0, 0))
    entry.external_attr = 0o100644 << 16
    with ZipFile(ROOT / 'punch-tape.zip', 'w') as archive:
        archive.writestr(entry, html, compress_type=ZIP_DEFLATED, compresslevel=9)
    if args.html:
        args.html.write_bytes(html)
