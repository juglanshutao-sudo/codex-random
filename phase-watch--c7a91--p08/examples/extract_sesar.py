"""Rebuild the sample with the two verified astroML-data/S82_RRLyr archives."""
from decimal import Decimal
import gzip
import hashlib
from pathlib import Path
import sys
import tarfile

base = Path(__file__).resolve().parent
expected = ["f6e767f6b3713f9024e1a33d530cc054f9decb071483ebc794465c478de6c53a",
            "17dfa90d65d2c91b15b21d76f00d7067266058cc9b2885b44d366f464fcb7614"]
if len(sys.argv) != 3:
    sys.exit("usage: python examples/extract_sesar.py table1.tar.gz table2.dat.gz")
files = list(map(Path, sys.argv[1:]))
for path, digest in zip(files, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        sys.exit(f"unexpected archive hash: {path}")
with tarfile.open(files[0]) as archive:
    rows = archive.extractfile("table1/1013184.dat").read().decode("ascii").splitlines()
with gzip.open(files[1],"rt") as table:
    params = next(line.split() for line in table if line.startswith("1013184 "))
offset = Decimal("2400000.5")
out = ["#TYPE=Extended", "#DELIM=comma", "#DATE=JD", "#OBSTYPE=CCD",
       "# SDSS Stripe 82 survey photometry from Sesar et al. (2010), ID 1013184.",
       "# Local analysis derivative. No fictitious AAVSO observer code is assigned.",
       "# SDSS mags and per-band times; MJD + 2400000.5. See examples/SOURCES.md.",
       "#NAME,DATE,MAG,MERR,FILT,TRANS,MTYPE,CNAME,CMAG,KNAME,KMAG,AMASS,GROUP,CHART,NOTES"]
for line, raw in enumerate(rows, 1):
    cols = raw.split()
    for j, band in enumerate("ugriz"):
        mjd, mag, err = cols[2+3*j:5+3*j]
        if Decimal(mag) == Decimal("-99.99"):
            continue
        out.append(",".join(["S82 1013184", str(Decimal(mjd)+offset),mag,err,"S"+band.upper(),
                             "NO","STD", *(["na"]*7),f"Table1 line {line} {band}"]))
(base/"sesar-1013184.txt").write_text("\n".join(out)+"\n")
print(f"{len(rows)} catalog visits; {len(out)-8} valid measurements; P={params[2]}; JD g epoch={Decimal(params[9])+offset}")
