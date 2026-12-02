#!/usr/bin/env python3
"""Assemble a complete A4 print run from a compiled Knotfolio folder."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def assemble(folio, direction, output):
    inkscape, pdfunite = (shutil.which(tool) for tool in ("inkscape", "pdfunite"))
    if not (inkscape and pdfunite):
        raise ValueError("PDF assembly requires inkscape and pdfunite on PATH")
    if output.exists() or output.is_symlink():
        raise ValueError(f"output already exists: {output}")
    manifest = json.loads((folio / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("scheme") != "knotfolio/1":
        raise ValueError("expected a knotfolio/1 manifest")
    count = manifest.get("pages_per_direction")
    if type(count) is not int or not 1 <= count <= 1429:
        raise ValueError("invalid page count in manifest")
    pages = [folio / direction / f"sheet-{i:04}.svg" for i in range(1, count + 1)]
    if not all(p.is_file() for p in pages):
        raise ValueError("a numbered SVG listed in the folio is missing")
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".knotfolio-print-") as tmp:
        work = Path(tmp).resolve()
        env = {**os.environ, "INKSCAPE_PROFILE_DIR": str(work / "profile"),
               "XDG_CACHE_HOME": str(work / "cache")}
        rendered = []
        for i, sheet in enumerate(pages):
            target = work / f"leaf-{i}.pdf"
            subprocess.run([inkscape, str(sheet.resolve()), "-o", str(target)],
                           check=True, env=env, capture_output=True)
            rendered.append(target)
        if len(rendered) > 1:
            book = work / "whole.pdf"
            subprocess.run([pdfunite, *map(str, rendered), str(book)], check=True, capture_output=True)
        else:
            book = rendered[0]
        os.link(book, output)
    print(f"{count} A4 page(s) · {direction} · {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folio", type=Path)
    parser.add_argument("direction", choices=("make", "unmake"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        assemble(args.folio, args.direction, args.output)
    except subprocess.CalledProcessError as error:
        parser.exit(2, f"print_book: {error.stderr.decode(errors='replace').strip() or error}\n")
    except (OSError, ValueError) as error:
        parser.exit(2, f"print_book: {error}\n")
