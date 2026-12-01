"""Build the offline entry point from the editable sources using Python stdlib."""
from base64 import b64encode
from pathlib import Path
import re

root = Path(__file__).resolve().parent

def read(name):
    return (root / name).read_text(encoding="utf-8")

def font_url(match):
    font = (root / "assets" / match.group(1)).read_bytes()
    return 'url("data:font/ttf;base64,' + b64encode(font).decode("ascii") + '")'

css = re.sub(r"""url\(["']?(?:\./)?assets/([\w.-]+\.ttf)["']?\)""", font_url, read("style.css"))
page, count = re.subn(r"""<link\b[^>]*\bhref=["'](?:\./)?style\.css["'][^>]*>""",
                      lambda _: "<style>\n" + css + "\n</style>", read("template.html"))
assert count == 1, "missing stylesheet link"
for script in ("model.js", "track.js", "telemetry.js", "app.js"):
    pattern = r"""<script\b[^>]*\bsrc=["'](?:\./)?""" + re.escape(script) + r"""["'][^>]*>\s*</script>"""
    page, count = re.subn(pattern, lambda _: "<script>\n" + read(script) + "\n</script>", page)
    assert count == 1, f"missing link to {script}"
assert not re.search(r"""(?:src|href)=["'](?:\./)?(?:assets/|[\w-]+\.(?:css|js)["'])""", page)
font_license = read("assets/OFL.txt")
page = page.replace("</head>", "<!-- Bundled Barlow fonts\n" + font_license + "\n-->\n</head>", 1)
(root / "index.html").write_text(page, encoding="utf-8")
print(f"Built {len(page.encode('utf-8')):,} bytes → index.html")
