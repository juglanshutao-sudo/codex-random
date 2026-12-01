"""Build the standalone, offline exhibit from its editable sources."""
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src"
SCRIPTS = ("logic.js", "session.js", "scale.js", "decoder.js", "app.js")


def build():
    template = (SOURCE / "page.html").read_text(encoding="utf-8")
    styles = (SOURCE / "style.css").read_text(encoding="utf-8")
    scripts = "\n".join((SOURCE / name).read_text(encoding="utf-8") for name in SCRIPTS)
    assert template.count("/*__STYLE__*/") == template.count("/*__SCRIPT__*/") == 1
    return template.replace("/*__STYLE__*/", styles).replace("/*__SCRIPT__*/", scripts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check that index.html matches the source")
    args = parser.parse_args()
    output = ROOT / "index.html"
    rendered = build()
    if args.check:
        if not output.is_file() or output.read_text(encoding="utf-8") != rendered:
            raise SystemExit("index.html is out of date. Run python3 build.py")
        print("index.html matches its sources.")
    else:
        output.write_text(rendered, encoding="utf-8")
        print(f"Built {output.name} ({output.stat().st_size:,} bytes)")
