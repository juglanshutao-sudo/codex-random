"""Build the downloadable offline edition with Python's standard library."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def bundle():
    page = (ROOT / "index.html").read_text(encoding="utf-8")

    def style(match):
        source = (ROOT / match[1]).read_text(encoding="utf-8")
        return f"<style>\n{source}\n</style>"

    def script(match):
        source = (ROOT / match[1]).read_text(encoding="utf-8")
        return f"<script>\n{source}\n</script>"

    page = re.sub(r'<link rel="stylesheet" href="([\w.-]+)">', style, page)
    return re.sub(r'<script src="([\w.-]+)"></script>', script, page)


if __name__ == "__main__":
    (ROOT / "selvedge-repair.html").write_text(bundle(), encoding="utf-8")
