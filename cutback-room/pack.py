"""Build the downloadable, self-contained edition using only the standard library."""
import base64
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def asset_url(path):
    image = ROOT / path
    mime = {".svg": "image/svg+xml", ".webp": "image/webp"}[image.suffix]
    return f"data:{mime};base64," + base64.b64encode(image.read_bytes()).decode("ascii")


def build():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="./style.css" />', "<style>\n" + css + "\n</style>")
    html = html.replace("./assets/mark.svg", asset_url("./assets/mark.svg"))
    scripts = []

    def collect(match):
        script = (ROOT / match[1]).read_text(encoding="utf-8")
        script = re.sub(r"\./assets/[\w-]+\.webp", lambda m: asset_url(m[0]), script)
        scripts.append("<script>\n" + script + "\n</script>")
        return ""

    html = re.sub(r'<script defer src="([^"]+)"></script>', collect, html)
    if len(scripts) != 4 or "./style.css" in html or "./assets/" in html:
        raise ValueError("The source layout has changed. Check the offline bundle inputs.")
    html = html.replace("</body>", "\n".join(scripts) + "\n</body>")
    member = ZipInfo("cutback-room.html")
    member.compress_type = ZIP_DEFLATED
    member.external_attr = 0o100644 << 16
    output = ROOT / "cutback-room.zip"
    with ZipFile(output, "w") as archive:
        archive.writestr(member, html.encode("utf-8"))
    return output


if __name__ == "__main__":
    print(build())
