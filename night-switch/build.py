"""Package the game as a single offline HTML document in a reproducible ZIP."""
from base64 import b64encode
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def standalone():
    page = (ROOT / 'index.html').read_text(encoding='utf-8')

    def css(match):
        return '<style>\n' + (ROOT / match[1]).read_text(encoding='utf-8') + '\n</style>'

    # Defer has no effect on inline scripts. Place them after the document body content.
    scripts = re.findall(r'<script defer src="\./([\w.-]+)"></script>', page)
    page = re.sub(r'  <script defer src="\./[\w.-]+"></script>\n', '', page)
    page = re.sub(r'<link rel="stylesheet" href="\./([\w.-]+)">', css, page)
    art = b64encode((ROOT / 'night-train.svg').read_bytes()).decode('ascii')
    page = page.replace('src="./night-train.svg"', 'src="data:image/svg+xml;base64,' + art + '"')
    javascript = []
    for script in scripts:
        source = (ROOT / script).read_text(encoding='utf-8')
        javascript.append('<script>\n' + source.replace('</script', '<\\/script') + '\n</script>')
    return page.replace('</body>', '\n'.join(javascript) + '\n</body>')


if __name__ == '__main__':
    entry = ZipInfo('夜班道岔.html', date_time=(2026, 1, 1, 0, 0, 0))
    entry.compress_type = ZIP_DEFLATED
    entry.external_attr = 0o644 << 16
    with ZipFile(ROOT / 'night-switch.zip', 'w') as archive:
        archive.writestr(entry, standalone().encode('utf-8'))
    print('night-switch.zip')
