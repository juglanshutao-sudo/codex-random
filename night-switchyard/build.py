"""Bundle the offline game using only Python's standard library."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parent
html = (root / "index.html").read_text(encoding="utf-8")
style = (root / "style.css").read_text(encoding="utf-8")
html = html.replace('<link rel="stylesheet" href="./style.css">', f"<style>\n{style}</style>")

# Inline scripts run after the controls exist. A defer attribute on an inline
# classic script would be ignored by the browser.
scripts = []
for filename in ("engine.js", "yard-art.js", "audio.js", "replay.js", "app.js"):
    tag = f'  <script defer src="./{filename}"></script>\n'
    if tag not in html:
        raise ValueError(f"Missing script tag for {filename}")
    html = html.replace(tag, "")
    code = (root / filename).read_text(encoding="utf-8")
    if "</script" in code.lower():
        raise ValueError(f"Cannot embed a literal script end tag in {filename}")
    scripts.append(f"<script>\n{code}</script>")
html = html.replace("</body>", "\n".join(scripts) + "\n</body>")

destination = root / "Night-Switchyard.zip"
with ZipFile(destination, "w") as archive:
    info = ZipInfo("Night-Switchyard.html", date_time=(2026, 1, 1, 0, 0, 0))
    info.external_attr = 0o644 << 16
    archive.writestr(info, html, compress_type=ZIP_DEFLATED, compresslevel=9)
print(destination.name)
