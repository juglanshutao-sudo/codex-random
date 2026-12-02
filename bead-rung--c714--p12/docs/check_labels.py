"""Optional export stress check: PyMuPDF reads full-extent text, including overflow."""
import argparse
import json
from pathlib import Path
import string
import subprocess
import sys
import tempfile
import pymupdf

ROOT = Path(__file__).resolve().parents[1]


def spans(page):
    blocks = page.get_text("dict", clip=pymupdf.INFINITE_RECT())["blocks"]
    return [s for b in blocks for line in b.get("lines", []) for s in line["spans"]]


def inspect(directory):
    draft = json.loads((ROOT / "examples/tideglass.json").read_text())
    draft.update(title="W" * 64, palette={c: {"name": "W" * 64, "hex": "#47747b"}
                                         for c in string.ascii_uppercase})
    source = directory / "stress.json"
    source.write_text(json.dumps(draft))
    out = directory / "bundle"
    subprocess.run([sys.executable, str(ROOT/"bead_rung.py"), "compile", str(source), str(out)],
                   check=True, capture_output=True)
    errors = []
    for name in ["preview.svg", "faces.svg", "sheet.pdf"]:
        with pymupdf.open(out/name) as doc:
            letters = []
            small = []
            overrun = []
            for page in doc:
                long = [s for s in spans(page) if "WW" in s["text"]]
                letters.extend(long)
                small.extend(s for s in long if s["size"] < 9.9)
                overrun.extend(s for s in long if s["bbox"][2] > page.rect.width - 20)
            size = min(s["size"] for s in letters)
            right = max(s["bbox"][2] for s in letters)
            count = sum(s["text"].count("W") for s in letters)
            print(f"{name}: pages={len(doc)}, width={doc[0].rect.width:.2f}, label right edge={right:.2f}, min label size={size:.2f}, label W glyphs={count}")
            if overrun or small:
                errors.append(f"{name}: {len(overrun)} overflow spans, {len(small)} undersized spans")
            if name.endswith(".svg") and count != 64:
                errors.append(f"{name}: incomplete title")
            if name.endswith(".pdf"):
                expected = 64 * (len(doc) + 26)
                if count not in (expected, expected + 1):
                    errors.append(f"{name}: incomplete title or inventory text")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, help="new empty folder to keep the probe outputs")
    args = parser.parse_args()
    if args.directory:
        args.directory.mkdir()
        inspect(args.directory)
    else:
        with tempfile.TemporaryDirectory() as temp:
            inspect(Path(temp))
