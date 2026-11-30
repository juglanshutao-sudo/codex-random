"""Build the offline edition with python3 build.py."""

import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "dist" / "Light-Post.zip"
STYLESHEET = re.compile(r'^ *<link rel="stylesheet" href="([^"]+)">$', re.MULTILINE)
SCRIPT = re.compile(r'^ *<script defer src="([^"]+)"></script>\n', re.MULTILINE)


def inline_asset(tag, filename):
    path = (ROOT / filename).resolve()
    path.relative_to(ROOT)
    source = path.read_text(encoding="utf-8")
    if f"</{tag}" in source.lower():
        raise ValueError(f"{filename} contains a closing {tag} tag")
    return f"<{tag}>\n{source}\n</{tag}>"


def standalone_html():
    template = (ROOT / "index.html").read_text(encoding="utf-8")
    scripts = [inline_asset("script", path) for path in SCRIPT.findall(template)]
    template = SCRIPT.sub("", template)
    template = STYLESHEET.sub(lambda match: inline_asset("style", match[1]), template)
    if re.search(r'<(?:script\b[^>]*\bsrc\s*=|link\b[^>]*\bstylesheet\b)', template, re.I):
        raise ValueError("An asset tag in index.html could not be inlined")
    if template.count("</body>") != 1:
        raise ValueError("Expected one closing body tag in index.html")
    return template.replace("</body>", "\n".join([*scripts, "</body>"]))


def main():
    html = standalone_html().encode("utf-8")
    entry = ZipInfo("Light-Post.html", date_time=(1980, 1, 1, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    OUTPUT.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        with ZipFile(temp_path, "w") as archive:
            archive.writestr(entry, html, compress_type=ZIP_DEFLATED, compresslevel=9)
        temp_path.replace(OUTPUT)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"{OUTPUT} ({OUTPUT.stat().st_size:,} bytes, HTML {len(html):,} bytes)")


if __name__ == "__main__":
    main()
