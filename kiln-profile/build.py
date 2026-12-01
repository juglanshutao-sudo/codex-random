"""Assemble a portable, dependency-free HTML instrument from the editable sources."""
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
scripts = ("geometry.js", "specimens.js", "render.js", "export.js", "app.js")
template = (SRC / "page.html").read_text(encoding="utf-8")
page = template.replace("<!-- STYLE -->", "<style>\n" + (SRC / "style.css").read_text(encoding="utf-8") + "\n</style>")
page = page.replace("<!-- SCRIPT -->", "\n".join("<script>\n" + (SRC / name).read_text(encoding="utf-8") + "\n</script>" for name in scripts))
destination = ROOT / "index.html"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true", help="verify the generated page matches its sources")
if parser.parse_args().check:
    if not destination.is_file() or destination.read_bytes() != page.encode("utf-8"):
        raise SystemExit("index.html is out of date; run python3 build.py")
    print("index.html matches its sources")
else:
    destination.write_bytes(page.encode("utf-8"))
    print(f"Built {destination.name} ({destination.stat().st_size:,} bytes)")
