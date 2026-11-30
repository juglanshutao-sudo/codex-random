"""Build the standalone paper music box using only the Python standard library."""
import base64
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src"


def build():
    page = (SOURCE / "template.html").read_text(encoding="utf-8")
    for marker, name in (("/* APP_STYLE */", "app.css"), ("/* ROLL_STYLE */", "roll.css"),
                         ("/* CASE_STYLE */", "case-view.css")):
        page = page.replace(marker, (SOURCE / name).read_text(encoding="utf-8"))
    artwork = base64.b64encode((ROOT / "assets/movement.webp").read_bytes()).decode("ascii")
    page = page.replace("__MOVEMENT__", "data:image/webp;base64," + artwork)
    scripts = ("music.js", "library.js", "roll.js", "print.js", "cases.js", "case-view.js", "app.js")
    content = "\n".join(
        "<script>\n" + (SOURCE / name).read_text(encoding="utf-8") + "\n</script>"
        for name in scripts
    )
    page = page.replace("<!-- SCRIPTS -->", content)
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    entry = ZipInfo("回针残谱修复室.html")
    entry.compress_type = ZIP_DEFLATED
    with ZipFile(ROOT / "Paper-Chime.zip", "w") as archive:
        archive.writestr(entry, page.encode("utf-8"))


if __name__ == "__main__":
    build()
