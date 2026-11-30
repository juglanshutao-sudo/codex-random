"""Build the portable offline edition with the Python standard library."""
from pathlib import Path
import argparse

root = Path(__file__).resolve().parent
sources = root / "src"
scripts = ("key.js", "art.js", "chart.js", "app.js")
shell = (sources / "shell.html").read_text(encoding="utf-8")
style = (sources / "style.css").read_text(encoding="utf-8")
code = "\n".join((sources / name).read_text(encoding="utf-8") for name in scripts)
if "</script" in code.lower():
    raise ValueError("An inline script contains an HTML end tag")
edition = shell.replace("@@STYLE@@", style).replace("@@SCRIPTS@@", code)
target = root / "index.html"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true", help="check the saved edition matches the sources")
if parser.parse_args().check:
    if not target.exists() or target.read_bytes() != edition.encode("utf-8"):
        raise SystemExit("index.html differs from the sources")
    print("index.html matches the sources")
else:
    target.write_bytes(edition.encode("utf-8"))
    print(f"Built {target.name} ({len(edition.encode('utf-8')):,} bytes)")
