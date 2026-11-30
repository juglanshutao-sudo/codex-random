"""Build the double-clickable Sherd Room edition using Python 3 only."""

import base64
import html
import re
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ASSET_URL = re.compile(r"""(?P<quote>['"])\./assets/(?P<name>[\w.-]+)(?P=quote)""")
MEDIA_TYPES = {".webp": "image/webp", ".woff2": "font/woff2"}


def replace_once(source, marker, replacement):
    if source.count(marker) != 1:
        raise ValueError(f"Expected exactly one {marker!r} in index.html")
    return source.replace(marker, replacement)


def bundle(root):
    def embed_asset(match):
        file = root / "assets" / match["name"]
        data = base64.b64encode(file.read_bytes()).decode("ascii")
        mime = MEDIA_TYPES[file.suffix.lower()]
        quote = match["quote"]
        return f"{quote}data:{mime};base64,{data}{quote}"

    page = (root / "index.html").read_text(encoding="utf-8")
    page = ASSET_URL.sub(embed_asset, page)
    # Keep the downloadable edition self-contained, including runtime-created images.
    policy = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:">"""
    page = replace_once(page, "<head>", f"<head>\n{policy}")
    css = (root / "style.css").read_text(encoding="utf-8")
    css = ASSET_URL.sub(embed_asset, css)
    css = re.sub(r"</(?=style\b)", r"<\\/", css, flags=re.IGNORECASE)
    page = replace_once(page, '<link rel="stylesheet" href="./style.css">',
                        f"<style>\n{css}\n</style>")

    for filename in ("engine.js", "board.js", "plate-export.js", "game.js"):
        script = (root / filename).read_text(encoding="utf-8")
        script = ASSET_URL.sub(embed_asset, script)
        # The HTML parser recognizes raw closing tags even inside JS strings.
        script = re.sub(r"</(?=script\b)", r"<\\/", script, flags=re.IGNORECASE)
        page = replace_once(page, f'<script src="./{filename}"></script>',
                            f"<script>\n{script}\n</script>")

    license_text = (root / "assets/FONT-LICENSE.txt").read_text(encoding="utf-8")
    license_html = f'<template id="font-license"><pre>{html.escape(license_text)}</pre></template>'
    return replace_once(page, "</body>", f"{license_html}\n</body>")


if __name__ == "__main__":
    output = ROOT / "sherd-room.html"
    content = bundle(ROOT).encode("utf-8")
    output.write_bytes(content)

    archive = output.with_suffix(".zip")
    member = zipfile.ZipInfo(output.name, date_time=(1980, 1, 1, 0, 0, 0))
    member.create_system = 3
    member.external_attr = 0o100644 << 16
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr(member, content, compress_type=zipfile.ZIP_DEFLATED)
    print(f"Built {output.name} ({len(content):,} bytes) and {archive.name} ({archive.stat().st_size:,} bytes)")
