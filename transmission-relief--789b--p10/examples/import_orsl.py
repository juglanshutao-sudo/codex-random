"""Retrieve five numeric observations from the published ORSL spectra."""
import argparse
import csv
import hashlib
import io
import urllib.request
from pathlib import Path

ROOT = ("https://raw.githubusercontent.com/ShannonHamp/ORSL_3D_Materials_Testing/"
        "a76cf37269442e357396025188233d540ad5721d/Data/PLA/White/")
BLOBS = ["087d3499c560bd9dd2c9090ee0ba1dea2c078a07",
         "84fa700ef2387550d0d1c89d7661427eecdf9737",
         "2279ab3ec4afe8b65b41c3c41aada3a80977c1b2",
         "0de71ce2bc94c2910d99794c9feb6c55da43dc35",
         "e64664a8f5e13a16ccbdb6938b129808b8c8a06e"]


def import_measurements(output):
    samples = []
    for mm, blob in enumerate(BLOBS):
        prefix = f"{mm}mm" if mm else "Reference"
        with urllib.request.urlopen(ROOT + prefix + "_WhitePLA00000.asd.txt", timeout=30) as response:
            raw = response.read()
        digest = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if digest != blob:
            raise ValueError("source blob differs from pinned Git object")
        rows = csv.reader(io.StringIO(raw.decode()), delimiter="\t")
        samples.append(next(row[1].strip() for row in rows if row[0] == "550"))
    with output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["thickness_mm", "signal", "dark", "open"])
        for mm, signal in enumerate(samples[1:], start=1):
            writer.writerow([mm, signal, 0, samples[0]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    import_measurements(parser.parse_args().output)
