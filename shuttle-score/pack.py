"""Bundle the offline instrument into a single HTML file inside a downloadable ZIP."""
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def build():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="./style.css">', f"<style>\n{css}\n</style>")
    scripts = re.findall(r'  <script defer src="\./([\w-]+\.js)"></script>\n', html)
    if not scripts or '<link rel="stylesheet"' in html:
        raise ValueError("Check the stylesheet and script references in index.html")
    # Inline deferred scripts run immediately, so insert them after the page elements.
    code = []
    for filename in scripts:
        html = html.replace(f'  <script defer src="./{filename}"></script>\n', "")
        source = (ROOT / filename).read_text(encoding="utf-8")
        code.append(f"<script>\n{source}\n</script>")
    html = html.replace("</body>", "\n".join(code) + "\n</body>")
    entry = ZipInfo("Shuttle-Score.html", (2026, 1, 1, 0, 0, 0))
    entry.external_attr = 0o100644 << 16
    with ZipFile(ROOT / "Shuttle-Score.zip", "w") as archive:
        archive.writestr(entry, html.encode("utf-8"), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    build()
