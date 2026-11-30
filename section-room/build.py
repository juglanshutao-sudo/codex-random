"""Build the standalone experiment using only the Python standard library."""
from pathlib import Path

root = Path(__file__).resolve().parent
source = root / "src"
html = (source / "page.html").read_text(encoding="utf-8")
for marker, name in (
    ("STYLE", "style.css"),
    ("ENGINE", "engine.js"),
    ("SPECIMENS", "specimens.js"),
    ("RENDER", "render.js"),
    ("APP", "app.js"),
):
    token = f"/*__{marker}__*/"
    assert html.count(token) == 1, f"Missing or duplicated template marker {marker}"
    html = html.replace(token, (source / name).read_text(encoding="utf-8"))
(root / "index.html").write_text(html, encoding="utf-8")
