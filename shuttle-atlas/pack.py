"""Bundle the studio as a single HTML document using only the standard library."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def inline_css(match):
    css = (ROOT / match[1]).read_text(encoding="utf-8")
    return "<style>\n" + css + "</style>"


def inline_script(match):
    script = (ROOT / match[1]).read_text(encoding="utf-8")
    if "</script" in script.lower():
        raise ValueError("Inline script contains a closing script tag: " + match[1])
    return "<script>\n" + script + "</script>"


if __name__ == "__main__":
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    html = re.sub(r'<link rel="stylesheet" href="([\w.-]+\.css)">', inline_css, html)
    html = re.sub(r'<script src="([\w.-]+\.js)"></script>', inline_script, html)
    (ROOT / "shuttle-atlas.html").write_text(html, encoding="utf-8")
