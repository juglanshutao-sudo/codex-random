"""Build or check the self-contained, offline HTML edition with Python 3."""
import argparse
from pathlib import Path

project = Path(__file__).resolve().parent
src = project / "src"

def build():
    template = (src / "template.html").read_text(encoding="utf-8")
    scripts = ["data.js", "art.js", "solver.js", "atlas.js", "studio.js"]
    parts = {
        "/* STUDIO_CSS */": "\n".join((src / name).read_text(encoding="utf-8") for name in ["studio.css", "atlas.css"]),
        "/* STUDIO_JS */": "\n".join((src / file).read_text(encoding="utf-8") for file in scripts),
    }
    for marker, content in parts.items():
        assert template.count(marker) == 1, marker
        template = template.replace(marker, content)
    return template

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    destination = project / "index.html"
    expected = build()
    if args.check:
        if not destination.exists() or destination.read_text(encoding="utf-8") != expected:
            raise SystemExit("index.html differs from source; run python3 build.py")
        print("index.html matches source")
    else:
        destination.write_text(expected, encoding="utf-8")
        print(f"Built {destination.name} ({destination.stat().st_size:,} bytes)")
