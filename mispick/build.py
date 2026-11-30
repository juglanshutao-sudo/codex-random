"""Build the self-contained offline studio from its editable sources."""
from pathlib import Path

root = Path(__file__).resolve().parent
page = (root / "index.html").read_text(encoding="utf-8")
css = (root / "style.css").read_text(encoding="utf-8")
page = page.replace('<link rel="stylesheet" href="style.css">', f"<style>\n{css}\n</style>")
for filename in ("weave.js", "textile.js", "draft-editor.js", "repair.js", "repair-ui.js", "studio.js"):
    tag = f'<script defer src="{filename}"></script>'
    if tag not in page:
        raise ValueError(f"Missing script reference to {filename}")
    page = page.replace(tag, "")
    script = (root / filename).read_text(encoding="utf-8")
    page = page.replace("</body>", f"<script>\n{script}\n</script>\n</body>")
(root / "mispick.html").write_text(page, encoding="utf-8")
