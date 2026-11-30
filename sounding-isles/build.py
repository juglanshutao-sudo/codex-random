"""Assemble the complete offline game into one directly playable HTML file."""
from base64 import b64encode
from pathlib import Path

root = Path(__file__).resolve().parent
html = (root / 'page.html').read_text()
cover = b64encode((root / 'cover.webp').read_bytes()).decode('ascii')
style = (root / 'style.css').read_text() + '\n.hero{background-image:var(--hero-overlay,none),url(data:image/webp;base64,' + cover + ')}'
html = html.replace('/* BASE_STYLE */', style)
for token, source in [('MODEL', 'voyage.js'), ('RADIO', 'radio.js'), ('CHART', 'chart.js'), ('APP', 'app.js')]:
    html = html.replace(f'/* {token}_SCRIPT */', (root / source).read_text())
out = root / 'dist'
out.mkdir(exist_ok=True)
(out / 'index.html').write_text(html)
