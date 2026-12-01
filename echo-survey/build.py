"""Assemble the offline survey instrument using the Python standard library."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"


def build():
    html = (SRC / "template.html").read_text(encoding="utf-8")
    for name in ("style.css", "survey.js", "traces.js", "report.js", "player.js", "app.js", "icons.html"):
        marker = "<!-- INSERT:icons -->" if name == "icons.html" else f"/* INSERT:{name} */"
        if html.count(marker) != 1:
            raise ValueError(f"Expected exactly one insertion point for {name}")
        html = html.replace(marker, (SRC / name).read_text(encoding="utf-8"))
    (ROOT / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
