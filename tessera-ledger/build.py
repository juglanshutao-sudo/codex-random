"""Compose the source into one HTML. Pass --zip to also create the download."""
import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src"
INCLUDE = re.compile(r"/\* @include:([\w.]+) \*/|<!-- @include:([\w.]+) -->")


def assemble():
    template = (SOURCE / "workshop.html").read_text(encoding="utf-8")

    def include(match):
        return (SOURCE / (match[1] or match[2])).read_text(encoding="utf-8")

    return INCLUDE.sub(include, template)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", action="store_true")
    output = assemble().encode("utf-8")
    (ROOT / "index.html").write_bytes(output)
    if parser.parse_args().zip:
        item = ZipInfo("index.html", (2026, 11, 30, 0, 0, 0))
        item.external_attr = 0o100644 << 16
        with ZipFile(ROOT / "tessera-ledger.zip", "w") as archive:
            archive.writestr(item, output, compress_type=ZIP_DEFLATED, compresslevel=9)
