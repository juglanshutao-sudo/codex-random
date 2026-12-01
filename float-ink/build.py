"""Build the offline page with Python's standard library."""
from base64 import b64encode
from pathlib import Path
import re

root = Path(__file__).resolve().parent
src = root / 'src'


def embed_font(match):
    location = src / match.group(1)
    mime = {'woff': 'font/woff', 'woff2': 'font/woff2', 'ttf': 'font/ttf'}[location.suffix[1:]]
    encoded = b64encode(location.read_bytes()).decode('ascii')
    return f'url("data:{mime};base64,{encoded}")'


def embed_script(match):
    filename = match.group(1)
    code = (src / filename).read_text()
    if '</script' in code.lower():
        raise ValueError(f'{filename} contains a closing script tag')
    return f'<script id="source-{Path(filename).stem}">\n{code}\n</script>'


font_license = (root / 'assets/type/Instrument-Serif-LICENSE.txt').read_text()
css = '/*\n' + font_license + '\n*/\n' + (src / 'studio.css').read_text()
css = re.sub(r'url\(["\']?([^)"\']+\.(?:woff2?|ttf))["\']?\)', embed_font, css)
page = (src / 'shell.html').read_text()
page, links = re.subn(r'<link\b(?=[^>]*href="studio.css")[^>]*>', lambda _: f'<style>\n{css}\n</style>', page)
if links != 1:
    raise ValueError('Expected one studio.css link')
page, scripts = re.subn(r'<script\s+src="([\w.-]+)"\s*></script>', embed_script, page)
if scripts != 5:
    raise ValueError(f'Expected five source script tags, found {scripts}')
(root / 'index.html').write_text(page)
print(f'Built index.html ({len(page.encode()):,} bytes)')
