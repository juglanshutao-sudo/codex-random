"""Pack the studio into a deterministic, self-contained HTML file."""
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def pack():
    html = (ROOT / "index.html").read_text(encoding="utf-8")

    def css(match):
        content = (ROOT / match[1]).read_text(encoding="utf-8")
        return "<style>\n" + content + "\n</style>"

    script_tag = r'<script\s+src="\./([\w.-]+)"\s+defer\s*></script>'
    scripts = re.findall(script_tag, html)
    if not scripts:
        raise ValueError("No studio scripts found in index.html")
    html = re.sub(r"^[ \t]*" + script_tag + r"[ \t]*\n?", "", html, flags=re.MULTILINE)
    html = re.sub(r'<link rel="stylesheet" href="\./([\w.-]+)"\s*/?>', css, html)
    javascript = "".join("<script>\n" + (ROOT / name).read_text(encoding="utf-8") +
                         "\n</script>\n" for name in scripts)
    return html.replace("</body>", javascript + "</body>")


if __name__ == "__main__":
    output = ROOT / "shuttle-loom.html"
    output.write_text(pack(), encoding="utf-8")
    archive = ROOT / "Shuttle-Works.zip"
    info = ZipInfo(output.name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    with ZipFile(archive, "w") as zipped:
        zipped.writestr(info, output.read_bytes())
    print(f"{output.name} ({output.stat().st_size} bytes), {archive.name} ({archive.stat().st_size} bytes)")
