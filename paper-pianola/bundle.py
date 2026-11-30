"""Build an offline ZIP containing a single, self-contained index.html."""

import base64
import mimetypes
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def asset_url(name):
    mime = mimetypes.guess_type(name)[0]
    encoded = base64.b64encode((ROOT / name).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def render():
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    css = re.sub(r"url\('\./([^']+)'\)", lambda m: f"url('{asset_url(m[1])}')", css)
    page = page.replace('<link rel="stylesheet" href="./style.css">', f"<style>\n{css}</style>")
    page = re.sub(r'(href|src)="\./([^"]+\.(?:png|svg))"', lambda m: f'{m[1]}="{asset_url(m[2])}"', page)

    scripts = []

    def collect_script(match):
        scripts.append((ROOT / match[1]).read_text(encoding="utf-8"))
        return ""

    page = re.sub(r'<script defer src="\./([^"]+)"></script>', collect_script, page)
    inline = "\n".join(f"<script>\n{source}</script>" for source in scripts)
    return page.replace("</body>", f"{inline}\n</body>")


if __name__ == "__main__":
    entry = ZipInfo("index.html")
    entry.compress_type = ZIP_DEFLATED
    entry.external_attr = 0o100644 << 16
    with ZipFile(ROOT / "paper-pianola.zip", "w") as archive:
        archive.writestr(entry, render().encode("utf-8"))
