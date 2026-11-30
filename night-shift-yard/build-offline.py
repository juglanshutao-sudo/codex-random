"""Build the portable, self-contained edition with the Python standard library."""

import base64
import re
from pathlib import Path

root = Path(__file__).resolve().parent
page = (root / "index.html").read_text(encoding="utf-8")
css = (root / "styles.css").read_text(encoding="utf-8")
page = page.replace('<link rel="stylesheet" href="styles.css">', f"<style>\n{css}</style>")
scripts = []
for filename in ("icons.js", "levels.js", "engine.js", "board.js", "app.js"):
    tag = f'<script defer src="{filename}"></script>'
    page, count = re.subn(r"^[ \t]*" + re.escape(tag) + r"[ \t]*\n", "", page, flags=re.M)
    if count != 1:
        raise ValueError(f"Expected one script reference to {filename}")
    scripts.append((root / filename).read_text(encoding="utf-8"))
# Inline classic scripts run after the page elements exist.
page = page.replace("</body>", "<script>\n" + "\n".join(scripts) + "\n</script>\n</body>")
locomotive_image = base64.b64encode((root / "locomotive.svg").read_bytes()).decode("ascii")
page = page.replace('src="locomotive.svg"', f'src="data:image/svg+xml;base64,{locomotive_image}"')
(root / "night-shift.html").write_text(page, encoding="utf-8")
