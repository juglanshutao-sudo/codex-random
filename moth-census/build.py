"""Build the standalone Moth Census edition with Python 3."""
from pathlib import Path

root = Path(__file__).resolve().parent
shell = (root / "shell.html").read_text(encoding="utf-8")
css = (root / "styles.css").read_text(encoding="utf-8")
scripts = []
for name in ["engine.js", "plates.js", "app.js"]:
    scripts.append("<script>\n" + (root / name).read_text(encoding="utf-8") + "\n</script>")
html = shell.replace("<!-- STYLE -->", "<style>\n" + css + "\n</style>")
(root / "index.html").write_text(html.replace("<!-- SCRIPTS -->", "\n".join(scripts)), encoding="utf-8")
