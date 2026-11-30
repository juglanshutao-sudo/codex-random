"""Bundle the editable studio into a single HTML file. Uses Python 3 only."""
from base64 import b64encode
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def bundle():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    mark = b64encode((ROOT / "mark.svg").read_bytes()).decode("ascii")
    html = html.replace('"mark.svg"', f'"data:image/svg+xml;base64,{mark}"')
    css = (ROOT / "studio.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="studio.css">', f"<style>\n{css}</style>")
    # Inline classic scripts execute immediately, so move them below the page.
    scripts = []
    for filename in ("woodcut.js", "press.js", "studio.js"):
        html = html.replace(f'  <script defer src="{filename}"></script>\n', "")
        source = (ROOT / filename).read_text(encoding="utf-8")
        scripts.append(f"<script>\n{source}</script>")
    html = html.replace("</body>", "\n".join(scripts) + "\n</body>")
    (ROOT / "tide-press.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    bundle()
