"""Build the portable HTML from local sources, using only the Python standard library."""
from pathlib import Path

root = Path(__file__).resolve().parent
sources = ("optics.js", "render.js", "specimens.js", "state.js", "studio.js")
template = (root / "workbench.html").read_text(encoding="utf-8")
style = (root / "studio.css").read_text(encoding="utf-8")
scripts = "\n".join(f"<script>\n{(root / file).read_text(encoding='utf-8')}\n</script>" for file in sources)
license_notice = (root / "LICENSE.txt").read_text(encoding="utf-8").strip()
template = template.replace("<!doctype html>", f"<!doctype html>\n<!--\n{license_notice}\n-->")
result = template.replace("<!-- STYLE -->", f"<style>\n{style}\n</style>")
(root / "index.html").write_text(result.replace("<!-- SCRIPTS -->", scripts), encoding="utf-8")
