"""Build the independent offline workbench, using only the Python standard library."""
import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
html = (SRC / "shell.html").read_text()
html = html.replace("@@STYLE@@", (SRC / "style.css").read_text())
for sample in ("pearl", "marble", "wave"):
    data = base64.b64encode((ROOT / "assets" / f"{sample}.jpg").read_bytes()).decode()
    html = html.replace(f"@@{sample}@@", "data:image/jpeg;base64," + data)
scripts = []
for name in ("solver", "repair", "plate", "app"):
    code = (SRC / f"{name}.js").read_text()
    if "</script" in code.lower():
        raise ValueError(f"Unsafe inline script terminator in {name}.js")
    scripts.append(f'<script id="{name}-source">\n{code}\n</script>')
html = html.replace("@@SCRIPTS@@", "\n".join(scripts))
if "@@" in html:
    raise ValueError("Unresolved template slot")
(ROOT / "index.html").write_text(html)
