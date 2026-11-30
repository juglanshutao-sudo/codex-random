"""Build the single-file edition using only the Python standard library."""
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
source = (ROOT / 'index.html').read_text(encoding='utf-8')
style_link = '<link rel="stylesheet" href="style.css">'
assert source.count(style_link) == 1
source = source.replace(style_link, '<style>\n' + (ROOT / 'style.css').read_text(encoding='utf-8') + '\n</style>')

# Inline scripts ignore defer, so place them in source order after the markup.
script_tag = re.compile(r'  <script src="([\w.-]+)" defer></script>\n')
scripts = []
for match in script_tag.finditer(source):
    code = (ROOT / match[1]).read_text(encoding='utf-8')
    if '</script' in code.lower():
        raise ValueError(f'Unescaped script terminator in {match[1]}')
    scripts.append('<script>\n' + code + '\n</script>')
assert scripts
source = script_tag.sub('', source).replace('</body>', '\n'.join(scripts) + '\n</body>')
target = ROOT / 'dist' / 'Shadowplay.html'
target.parent.mkdir(exist_ok=True)
target.write_text(source, encoding='utf-8')
# The ZIP downloads consistently from GitHub and contains just the playable file.
archive = target.with_suffix('.zip')
entry = ZipInfo(target.name)
entry.compress_type = ZIP_DEFLATED
entry.external_attr = 0o100644 << 16
with ZipFile(archive, 'w') as package:
    package.writestr(entry, target.read_bytes())
print(target)
print(archive)
