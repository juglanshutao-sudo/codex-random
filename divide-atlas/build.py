"""Assemble the self-contained atlas with the Python standard library."""
from pathlib import Path

root = Path(__file__).resolve().parent
source = root / "src"
page = (source / "page.html").read_text(encoding="utf-8")
page = page.replace("/*__STYLE__*/", (source / "atlas.css").read_text(encoding="utf-8"))
scripts = ("hydrology", "terrain", "cartography", "overlay", "print", "app")
blocks = ["<script>\n" + (source / f"{name}.js").read_text(encoding="utf-8") + "\n</script>" for name in scripts]
(root / "index.html").write_text(page.replace("<!--__SCRIPTS__-->", "\n".join(blocks)), encoding="utf-8")
