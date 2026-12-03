"""Acquire or verify the CAMRAS observation, or regenerate the bundled raw excerpt."""
import argparse
import hashlib
import lzma
import shutil
import tempfile
import urllib.request
from pathlib import Path

BASE="https://data.camras.nl/pulsars/"
PREFIX="2017-09-20-07%3A05%3A00_B0329+54"
FILES={
    "B0329+54.fil":(".fil","8b3660e135006dcb70ba1e9325837f5a60dd01f7a6554f0b97cb4f5164c813fe"),
    "B0329+54.npy":(".npy","c5f6df4d953a4274970b744d9904b04f63a482bf74d3601084e1b6c1529362c8"),
    "B0329+54.txt":(".txt","28f6b451ce685c0817a00126999f6527fe1ce05c14940297ce35015e1e41b0a4"),
}
SPECTRA=16384
PREFIX_BYTES=388+SPECTRA*256*2


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def fetch(out):
    out.mkdir(parents=True,exist_ok=True)
    for name,(suffix,expected) in FILES.items():
        path=out/name
        if path.exists():
            if digest(path)!=expected:
                raise ValueError(f"Existing {path} failed SHA-256; move it before retrying")
            print(f"Verified {name}")
            continue
        with tempfile.TemporaryDirectory(dir=out) as stage:
            temp=Path(stage)/name
            with urllib.request.urlopen(BASE+PREFIX+suffix,timeout=180) as src, temp.open("wb") as dest:
                shutil.copyfileobj(src,dest,1<<20)
            if digest(temp)!=expected:
                raise ValueError(f"Incomplete or changed remote file: {name}")
            temp.replace(path)
        print(f"Fetched and verified {name}")


def excerpt(raw,out):
    if digest(raw)!=FILES["B0329+54.fil"][1]:
        raise ValueError("Excerpt requires the verified CAMRAS observation")
    with raw.open("rb") as f:
        data=f.read(PREFIX_BYTES)
    out.write_bytes(lzma.compress(data,preset=6))
    print(f"{SPECTRA} complete original spectra; {len(data)} raw bytes; SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    actions=p.add_subparsers(dest="action",required=True)
    actions.add_parser("fetch").add_argument("out",type=Path)
    sub=actions.add_parser("excerpt")
    sub.add_argument("raw",type=Path)
    sub.add_argument("out",type=Path)
    a=p.parse_args()
    try:
        if a.action=="fetch": fetch(a.out)
        else: excerpt(a.raw,a.out)
    except (ValueError,OSError) as exc:
        p.exit(2,f"camras: {exc}\n")
