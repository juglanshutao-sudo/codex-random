"""Rebuild the standalone HTML using only the Python standard library."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ["model.js", "studies.js", "drawing.js", "print.js", "src/app.js"]


def render():
    template = (ROOT / "src/template.html").read_text(encoding="utf-8")
    css = (ROOT / "src/style.css").read_text(encoding="utf-8")
    scripts = "\n".join(
        "<script>\n" + (ROOT / name).read_text(encoding="utf-8") + "\n</script>"
        for name in SCRIPTS
    )
    return template.replace("/* STYLE */", css).replace("<!-- SCRIPTS -->", scripts)


if __name__ == "__main__":
    (ROOT / "index.html").write_text(render(), encoding="utf-8")
