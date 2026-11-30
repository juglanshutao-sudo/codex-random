"""Download original Kepler long-cadence FITS files for Kepler-18 from MAST's public S3 mirror.

Run: python fetch_data.py
Python 3.8+ standard library, network access. Output is written beside this script.
"""

import concurrent.futures
import hashlib
import json
import re
import tempfile
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BUCKET = "https://s3.amazonaws.com/stpubdata"
PREFIX = "kepler/public/lightcurves/0086/008644288/"
TARGET = 8644288
OUTPUT = Path(__file__).resolve().parent / "data"
NAMESPACE = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}


def read_url(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=40) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def s3_objects():
    query = urllib.parse.urlencode({"list-type": "2", "prefix": PREFIX})
    return_url = BUCKET + "?" + query
    root = ET.fromstring(read_url(return_url))
    if root.findtext("s3:IsTruncated", namespaces=NAMESPACE) != "false":
        raise ValueError("Unexpected paginated listing")
    for obj in root.findall("s3:Contents", NAMESPACE):
        key = obj.findtext("s3:Key", namespaces=NAMESPACE)
        if re.fullmatch(re.escape(PREFIX) + r"kplr008644288-\d+_llc\.fits", key):
            yield (key, int(obj.findtext("s3:Size", namespaces=NAMESPACE)),
                   obj.findtext("s3:ETag", namespaces=NAMESPACE).strip('"'))


def header(payload, offset=0):
    values = {}
    for position in range(offset, len(payload), 80):
        card = payload[position:position + 80].decode("ascii")
        key = card[:8].strip()
        if key == "END":
            return values, ((position + 80 + 2879) // 2880) * 2880
        if card[8:10] == "= ":
            value = card[10:].split("/", 1)[0].strip().strip("'").strip()
            values[key] = value
    raise ValueError("Incomplete FITS header")


def fetch(obj):
    key, size, etag = obj
    name = key.rsplit("/", 1)[-1]
    target = OUTPUT / name
    url = BUCKET + "/" + key
    payload = target.read_bytes() if target.exists() else b""
    if len(payload) != size or hashlib.md5(payload).hexdigest() != etag:
        payload = read_url(url)
    if len(payload) != size or hashlib.md5(payload).hexdigest() != etag:
        raise ValueError("S3 object length or ETag mismatch: " + name)
    primary, offset = header(payload)
    columns, _ = header(payload, offset)
    if primary.get("SIMPLE") != "T" or int(primary["KEPLERID"]) != TARGET:
        raise ValueError("Incorrect target or FITS signature: " + name)
    if primary.get("OBSMODE") != "long cadence" or columns.get("EXTNAME") != "LIGHTCURVE":
        raise ValueError("Unexpected cadence or extension: " + name)
    fields = {v for k, v in columns.items() if re.fullmatch(r"TTYPE\d+", k)}
    if not {"TIME", "PDCSAP_FLUX", "PDCSAP_FLUX_ERR", "SAP_QUALITY"} <= fields:
        raise ValueError("Missing science column: " + name)
    # Atomic replacement keeps interrupted downloads from contaminating a rerun.
    if not target.exists() or target.read_bytes() != payload:
        with tempfile.NamedTemporaryFile(dir=OUTPUT, delete=False) as out:
            out.write(payload)
        Path(out.name).replace(target)
    return {
        "filename": name, "url": url,
        "quarter": int(primary["QUARTER"]), "n_cadences": int(columns["NAXIS2"]),
        "data_release": int(primary["DATA_REL"]), "start_bkjd": float(columns["TSTART"]),
        "stop_bkjd": float(columns["TSTOP"]), "bytes": size,
        "md5_s3_etag": etag, "sha256": hashlib.sha256(payload).hexdigest(),
    }


def main():
    OUTPUT.mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        entries = sorted(pool.map(fetch, s3_objects()), key=lambda item: item["quarter"])
    if [item["quarter"] for item in entries] != list(range(18)):
        raise ValueError("Unexpected Kepler-18 long-cadence quarter coverage")
    manifest = {
        "target": "Kepler-18", "kic": TARGET, "koi": "KOI-137", "mission": "Kepler",
        "archive": "MAST STScI public data on AWS", "archive_prefix": BUCKET + "/" + PREFIX,
        "product": "Kepler Science Operations Center long-cadence light curves",
        "flux_column": "PDCSAP_FLUX", "time_reference": "BKJD = BJD_TDB - 2454833.0",
        "files": entries,
    }
    with tempfile.NamedTemporaryFile(mode="w", dir=OUTPUT, delete=False) as out:
        json.dump(manifest, out, indent=2)
        out.write("\n")
    Path(out.name).replace(OUTPUT / "manifest.json")
    print(f"Verified {len(entries)} FITS files covering Q0–Q17 in {OUTPUT}")


if __name__ == "__main__":
    main()
