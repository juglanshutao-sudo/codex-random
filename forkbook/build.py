"""Assemble the standalone, offline edition from the editable sources."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src"
css = "\n".join((SOURCE / name).read_text(encoding="utf-8") for name in
                ("desk.css", "page.css", "guide.css", "reader.css", "branch-editor.css", "route-map.css", "print.css"))
js = "\n".join((SOURCE / name).read_text(encoding="utf-8") for name in
               ("model.js", "art.js", "page.js", "guide.js", "routes.js", "reader.js", "branch-editor.js", "route-map.js", "app.js"))
template = (SOURCE / "shell.html").read_text(encoding="utf-8")
(ROOT / "index.html").write_text(template.replace("/* BUNDLE_CSS */", css)
                                 .replace("/* BUNDLE_JS */", js), encoding="utf-8")
