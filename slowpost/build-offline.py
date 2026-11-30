"""Bundle Slowpost as a downloadable zip containing one offline HTML document."""
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def inline_script(match):
    filename = match.group(1)
    source = (ROOT / filename).read_text(encoding="utf-8")
    if "</script" in source.lower():
        raise ValueError(f"Cannot inline a closing script tag in {filename}")
    return f"<script>\n{source}\n</script>"


def main():
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    page = page.replace('<link rel="stylesheet" href="./style.css">', f"<style>\n{css}\n</style>")
    page = re.sub(r'<script defer src="\./([\w-]+\.js)"></script>', inline_script, page)
    entry = ZipInfo("slowpost.html")  # Stable timestamp for reproducible downloads.
    entry.compress_type = ZIP_DEFLATED
    entry.external_attr = 0o100644 << 16
    with ZipFile(ROOT / "slowpost.zip", "w") as archive:
        archive.writestr(entry, page.encode("utf-8"))


if __name__ == "__main__":
    main()
