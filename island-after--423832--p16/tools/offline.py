"""Build one file-openable page using the source modules and a native import map."""
import base64
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
html = (root / "index.html").read_text()
css = (root / "style.css").read_text()
imports = {}
for path in sorted((root / "src").glob("*.js")):
    source = re.sub(r'from (["\'])\./', r'from \1island/', path.read_text())
    encoded = base64.b64encode(source.encode()).decode()
    imports["island/" + path.name] = "data:text/javascript;base64," + encoded
html = re.sub(r'<link\s+rel="stylesheet"\s+href="./style.css"\s*/?>',
              lambda _: "<style>\n" + css + "\n</style>", html)
html = re.sub(r'<script type="module" src="./src/app.js"></script>',
              lambda _: '<script type="importmap">' + json.dumps({"imports": imports}) +
              '</script><script type="module">import "island/app.js";</script>', html)
(root / "offline.html").write_text(html)
