"""Assemble the readable sources into one self-contained, offline HTML file."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"


def build():
    html = (SRC / "shell.html").read_text(encoding="utf-8")
    for marker, names in {
        "STYLE": ["style.css"],
        "GUIDE": ["guide.html"],
        "SCRIPT": ["model.js", "plates.js", "page.js", "app.js"],
    }.items():
        contents = "\n".join((SRC / name).read_text(encoding="utf-8") for name in names)
        token = f"<!-- {marker} -->"
        if html.count(token) != 1:
            raise ValueError(f"Expected a single {token} in shell.html")
        html = html.replace(token, contents)
    (ROOT / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
