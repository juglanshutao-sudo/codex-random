"""Assemble the portable workbench from its original, readable source files."""
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
SCRIPTS = ("model.js", "art.js", "app.js")


def assemble():
    template = (SRC / "shell.html").read_text(encoding="utf-8")
    style = (SRC / "style.css").read_text(encoding="utf-8")
    scripts = "\n".join((SRC / name).read_text(encoding="utf-8") for name in SCRIPTS)
    for token in ("<!--STYLE-->", "<!--SCRIPTS-->"):
        if template.count(token) != 1:
            raise ValueError(f"Expected one {token} in shell.html")
    return (template.replace("<!--STYLE-->", "\n" + style + "\n")
                    .replace("<!--SCRIPTS-->", "\n" + scripts + "\n"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify index.html matches source")
    args = parser.parse_args()
    output = ROOT / "index.html"
    document = assemble()
    if args.check:
        if not output.exists() or output.read_text(encoding="utf-8") != document:
            raise SystemExit("index.html differs from source. Run python3 build.py.")
        print("index.html matches all source files")
    else:
        output.write_text(document, encoding="utf-8")
        print(f"Wrote {output.name} ({output.stat().st_size:,} bytes)")
