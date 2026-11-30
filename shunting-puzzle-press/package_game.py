"""Assemble a downloadable, self-contained HTML edition of Night Shift Yard."""
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parent


def package():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "styles.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="styles.css">', f"<style>\n{css}\n</style>")
    scripts = []
    for name in ("engine.js", "yard-art.js", "guide.js", "editor.js", "app.js"):
        tag = f'<script src="{name}" defer></script>'
        if html.count(tag) != 1:
            raise ValueError(f"Missing or ambiguous source reference for {name}")
        html = html.replace(tag, "")
        script = (ROOT / name).read_text(encoding="utf-8")
        scripts.append(f"<script>\n{script}\n</script>")
    html = html.replace("</body>", "\n".join(scripts) + "\n</body>")
    member = zipfile.ZipInfo("night-shift-yard.html", (2026, 1, 1, 0, 0, 0))
    member.compress_type = zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(ROOT / "play.zip", "w") as archive:
        archive.writestr(member, html.encode("utf-8"))


if __name__ == "__main__":
    package()
