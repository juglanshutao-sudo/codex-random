"""Build the downloadable, self-contained edition using only the Python standard library."""
import base64
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def build():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    for name in ("style.css", "board.css"):
        tag = f'<link rel="stylesheet" href="{name}">'
        assert html.count(tag) == 1, name
        html = html.replace(tag, "<style>\n" + (ROOT / name).read_text(encoding="utf-8") + "</style>")
    for name in ("rail.js", "board.js", "app.js"):
        tag = f'<script src="{name}"></script>'
        script = (ROOT / name).read_text(encoding="utf-8")
        assert html.count(tag) == 1 and "</script" not in script.lower(), name
        html = html.replace(tag, "<script>\n" + script + "</script>")
    art = base64.b64encode((ROOT / "locomotive.webp").read_bytes()).decode("ascii")
    assert html.count('src="locomotive.webp"') == 1
    html = html.replace('src="locomotive.webp"', f'src="data:image/webp;base64,{art}"')
    target = ROOT / "last-train.html"
    target.write_text(html, encoding="utf-8")
    archive = ROOT / "last-train.zip"
    entry = ZipInfo(target.name, date_time=(1980, 1, 1, 0, 0, 0))
    entry.compress_type = ZIP_DEFLATED
    entry.external_attr = 0o100644 << 16
    with ZipFile(archive, "w") as package:
        package.writestr(entry, target.read_bytes())
    print(f"{target.name} ({target.stat().st_size:,} bytes), {archive.name} ({archive.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
