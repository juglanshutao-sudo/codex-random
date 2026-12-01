"""Build the offline edition from the adjacent source files using Python 3."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"


def build():
    style = (SRC / "style.css").read_text(encoding="utf-8")
    layout = (SRC / "layout.html").read_text(encoding="utf-8")
    scripts = ["mechanism.js", "editions.js", "print.js", "controller.js"]
    blocks = [
        "<script>\n" + (SRC / name).read_text(encoding="utf-8") + "\n</script>"
        for name in scripts
    ]
    return "\n".join([
        "<!doctype html>", '<html lang="zh-CN">', "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="theme-color" content="#f5f1e7">',
        '<link rel="icon" href="data:,">',
        "<title>回线印务所 · Roulette Press</title>",
        "<style>", style, "</style>", "</head>", "<body>",
        layout, *blocks, "</body>", "</html>", "",
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the existing index.html")
    args = parser.parse_args()
    output = ROOT / "index.html"
    expected = build().encode("utf-8")
    if args.check:
        if not output.is_file() or output.read_bytes() != expected:
            raise SystemExit("index.html differs from the source. Run python3 build.py.")
        print("index.html matches the source.")
    else:
        output.write_bytes(expected)
        print(f"Built {output.name} ({len(expected):,} bytes)")
