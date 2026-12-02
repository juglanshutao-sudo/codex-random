"""Offline conversion of the vendored PyEphem table. No package import or execution."""
from pathlib import Path
import hashlib
import json
import re
ROOT = Path(__file__).resolve().parent.parent
raw = (ROOT / "data/pyephem-stars.txt").read_bytes()
git_hash = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
assert git_hash == "0f02ab85331107a79917832d9f12862a13e91c41", git_hash
rows = [line.split(",") for line in raw.decode().splitlines() if re.match(r"^[\w -]+,f\|", line)]
aliases = {"Adara", "Agena", "Albereo", "Alcaid", "Etamin", "Formalhaut", "Gienah Corvi", "Sirrah"}
stars = []
for name, _spectral, ra, dec, mag in rows:
    if name in aliases:
        continue
    ra, pmra = map(float, ra.split("|"))
    dec, pmdec = map(float, dec.split("|"))
    stars.append(dict(name=name, ra=ra, dec=dec, pmra=pmra, pmdec=pmdec, mag=float(mag)))
assert len({(s["ra"],s["dec"]) for s in stars}) == len(stars)
license_text = (ROOT / "data/PYEPHEM-LICENSE.txt").read_text()
(ROOT / "data/catalog.js").write_text("globalThis.STARS = " + json.dumps(stars,separators=(",",":")) + ";\n" + "globalThis.CATALOG_LICENSE = "+json.dumps(license_text)+";\n")
print(f"{len(rows)} names, {len(aliases)} aliases removed, {len(stars)} distinct objects.")
