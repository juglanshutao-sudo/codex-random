"""Assemble the offline editor from local, reviewable sources."""
from base64 import b64encode
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PHOTOS = [
    ("bridge", "金门大桥", "Daniel Schwen", "Golden Gate Bridge by night", "Golden_Gate_Bridge_by_night.jpg", "CC BY-SA 3.0"),
    ("desert", "精致拱门", "Palacemusic", "Delicate arch sunset", "Delicate_arch_sunset.jpg", "CC BY-SA 3.0"),
    ("alpine", "梦莲湖", "Gorgo", "Moraine Lake 17092005", "Moraine_Lake_17092005.jpg", "公有领域"),
]


def read(name):
    return (SRC / name).read_text(encoding="utf-8")


def build():
    library = []
    for key, title, author, original, filename, license_name in PHOTOS:
        data = b64encode((ROOT / "assets" / (key + ".webp")).read_bytes()).decode("ascii")
        library.append(dict(key=key, title=title, author=author, original=original,
                            url="https://commons.wikimedia.org/wiki/File:" + filename,
                            license=license_name, src="data:image/webp;base64," + data))
    core = read("seam.js") + "\n" + read("atlas.js")
    parts = {"STYLE": read("style.css"), "ASSETS": "const PHOTOS = " + json.dumps(library, ensure_ascii=False) + ";",
             "WORKER": core + "\n" + read("worker.js"), "CORE": core + "\n" + read("brush.js") + "\n" + read("png-credit.js"),
             "APP": read("app.js")}
    html = read("shell.html")
    for marker, content in parts.items():
        token = "{{" + marker + "}}"
        if html.count(token) != 1:
            raise ValueError("Expected one " + token)
        html = html.replace(token, content)
    (ROOT / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
