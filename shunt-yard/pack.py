"""Build the single-file edition with Python's standard library."""
import base64
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SCRIPTS = ("engine.js", "yard.js", "studio.js", "app.js")


def make_html():
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    for filename in ("style.css", "studio.css"):
        css = (ROOT / filename).read_text(encoding="utf-8")
        page = page.replace(f'<link rel="stylesheet" href="{filename}">', f"<style>\n{css}\n</style>")
    for filename in ("mark.svg", "yard-print.svg"):
        encoded = base64.b64encode((ROOT / filename).read_bytes()).decode("ascii")
        page = page.replace(f'"{filename}"', f'"data:image/svg+xml;base64,{encoded}"')
    scripts = []
    for filename in SCRIPTS:
        tag = f'<script defer src="{filename}"></script>'
        page = page.replace(tag, "")
        source = (ROOT / filename).read_text(encoding="utf-8")
        scripts.append(f"<script>\n{source}\n</script>")
    return page.replace("</body>", "\n".join(scripts) + "\n</body>")


if __name__ == "__main__":
    target = ROOT / "shunt-yard.zip"
    entry = ZipInfo("折返货场.html", date_time=(2026, 1, 1, 0, 0, 0))
    entry.external_attr = 0o100644 << 16
    with ZipFile(target, "w") as archive:
        archive.writestr(entry, make_html().encode("utf-8"), compress_type=ZIP_DEFLATED, compresslevel=9)
    print(f"{target.name} ({target.stat().st_size:,} bytes)")
