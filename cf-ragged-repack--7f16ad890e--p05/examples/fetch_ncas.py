"""Fetch one versioned NCAS cfdm tutorial file and verify its recorded digest."""
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
import argparse
import hashlib

URL = "https://ncas-cms.github.io/cfdm-docs/1.11.0.0/_downloads/cfdm_tutorial_files.zip"
SHA = "ea9429244e5c58b9e71118b8dd18fdb71b14c964c38c0324f36e07099b199c3f"

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    with urlopen(URL, timeout=30) as response, ZipFile(BytesIO(response.read())) as archive:
        payload = archive.read("contiguous.nc")
    if hashlib.sha256(payload).hexdigest() != SHA:
        p.exit(2, "unexpected tutorial file digest\n")
    with args.output.open("xb") as f:
        f.write(payload)
    print(f"{SHA}  {args.output}")
