"""Pack the game into a single offline HTML file using the Python standard library."""
from pathlib import Path
import re

root = Path(__file__).resolve().parent
page = (root / "ui.html").read_text(encoding="utf-8")


def inline_script(match):
    source = (root / match[1]).read_text(encoding="utf-8")
    if "</script" in source.lower():
        raise ValueError(f"Unexpected closing script tag in {match[1]}")
    return f"<script>\n{source}\n</script>"


page = re.sub(
    r'  <link rel="stylesheet" href="\./style.css">',
    lambda _: "<style>\n" + (root / "style.css").read_text(encoding="utf-8") + "\n</style>",
    page,
)
page = re.sub(r'<script src="\./([\w.-]+)"></script>', inline_script, page)
(root / "index.html").write_bytes(page.encode("utf-8"))
