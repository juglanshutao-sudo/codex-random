"""Build a double-clickable, offline edition using only the Python standard library."""
import base64
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "dist" / "Afterimage-Darkroom.zip"


def standalone():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "darkroom.css").read_text(encoding="utf-8")
    font = (ROOT / "assets/type/instrument-serif-italic.ttf").read_bytes()
    font_url = "data:font/ttf;base64," + base64.b64encode(font).decode("ascii")
    css = css.replace("assets/type/instrument-serif-italic.ttf", font_url)
    style_tag = re.compile(r'<link\s+rel="stylesheet"\s+href="darkroom\.css"\s*/?>')
    html, count = style_tag.subn(lambda _: f"<style>\n{css}</style>", html)
    if count != 1:
        raise ValueError("Expected one darkroom stylesheet")
    scripts = []

    def embed_script(match):
        source = (ROOT / match.group(1)).read_text(encoding="utf-8")
        scripts.append("<script>\n" + source + "\n</script>")
        return ""

    html = re.sub(r'<script\s+defer\s+src="([^"]+)"></script>', embed_script, html)
    if not scripts or ' defer src=' in html:
        raise ValueError("Could not embed all deferred scripts")
    return html.replace("</body>", "\n".join(scripts) + "\n</body>")


def build():
    files = {
        "Afterimage.html": standalone(),
        "照片来源.md": (ROOT / "assets/SOURCES.md").read_text(encoding="utf-8"),
        "字体授权.txt": (ROOT / "assets/type/Instrument-Serif-LICENSE.txt").read_text(encoding="utf-8"),
    }
    ARCHIVE.parent.mkdir(exist_ok=True)
    with ZipFile(ARCHIVE, "w") as archive:
        for filename, content in files.items():
            item = ZipInfo(filename, (2020, 1, 1, 0, 0, 0))
            item.compress_type = ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            archive.writestr(item, content.encode("utf-8"))
    print(ARCHIVE.relative_to(ROOT), ARCHIVE.stat().st_size, "bytes")


if __name__ == "__main__":
    build()
