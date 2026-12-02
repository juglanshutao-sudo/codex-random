"""Optional online verification of the two CC0 tables and the public acquisition dimensions."""
import hashlib
from pathlib import Path
import struct
from urllib.request import Request, urlopen
import zlib

HERE = Path(__file__).resolve().parent
ID = "sub-THP0001_ses-THP0001CCF1_acq-GD31_run-01_dwi"
PREFIX = f"sub-THP0001/ses-THP0001CCF1/dwi/{ID}"
REV = "58e3c84e87a129bc7fba61cbd702e76fdb8bb83e"
RAW = f"https://raw.githubusercontent.com/OpenNeuroDatasets/ds000206/{REV}/"
for suffix in [".bval", ".bvec"]:
    with urlopen(RAW + PREFIX + suffix, timeout=20) as response:
        table = response.read()
    if table != (HERE / ("run" + suffix)).read_bytes():
        raise SystemExit(f"archived table differs: {suffix}")
    print(suffix, len(table), hashlib.sha256(table).hexdigest())

url = "https://s3.amazonaws.com/openneuro.org/ds000206/" + PREFIX + ".nii.gz"
with urlopen(Request(url, headers={"Range": "bytes=0-1023"}), timeout=20) as response:
    prefix = response.read(1024)
header = zlib.decompressobj(31).decompress(prefix, 348)
digest = hashlib.sha256(header).hexdigest()
if digest != "25be8c6edab8a8b2ec4572d2059308e12d067ba336135bde6952c2de1a816bd9":
    raise SystemExit("public NIfTI header changed")
print("header SHA-256", digest)
print("NIfTI dim", struct.unpack_from("<8h", header, 40))
