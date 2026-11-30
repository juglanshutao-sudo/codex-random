"""Build the self-contained, file://-compatible edition using Python 3."""
from pathlib import Path

root = Path(__file__).resolve().parent
source = root / 'src'
modules = ['model', 'moth', 'specimens', 'wheel', 'print', 'app']
markup = (source / 'shell.html').read_text(encoding='utf-8')
styles = (source / 'style.css').read_text(encoding='utf-8')
scripts = '\n'.join((source / f'{module}.js').read_text(encoding='utf-8') for module in modules)
if '</script' in scripts.lower():
    raise ValueError('An inline script contains a closing script tag')
page = markup.replace('/* INLINE_STYLES */', styles).replace('/* INLINE_SCRIPTS */', scripts)
(root / 'index.html').write_text(page, encoding='utf-8')
