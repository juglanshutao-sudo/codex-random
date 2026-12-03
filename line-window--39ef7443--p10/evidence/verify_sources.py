"""Cross-check actual pinned sources with Astropy WCS, independently of our card reader."""
import argparse
import hashlib
import json
import subprocess
import sys
import warnings
from decimal import Decimal
from pathlib import Path

import astropy
import astropy.units as u
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

ROOT = Path(__file__).resolve().parents[1]


def run(name, path, sha):
    actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    assert actual_sha == sha, (path.name, actual_sha)
    conf = ROOT / "examples" / f"{name}-fits.json"
    proc = subprocess.run([sys.executable, str(ROOT/"line_window.py"),str(conf),"--fits",str(path),"--json"],
                          text=True,capture_output=True,check=True)
    report = json.loads(proc.stdout,parse_float=Decimal)
    if name == "3c353":
        header = fits.Header.fromtextfile(path,endcard=False)
        ids = json.loads(conf.read_text())["fits"]["edge_indices"]
    else:
        header = fits.getheader(path)
        ids = list(range(215,235))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FITSFixedWarning)
        spec = WCS(header, key=" ").spectral
        values = spec.pixel_to_world_values(np.asarray(ids)-0.5)
    if name == "hi4pi":
        values = (values*u.m/u.s).to_value(u.Hz,equivalencies=u.doppler_radio(header["RESTFRQ"]*u.Hz))
    err = 0
    for i, row in enumerate(report["channels"]):
        assert row["native_channels_1_based"] == [min(ids[i:i+2])+1,max(ids[i:i+2])]
        err = max(err, max(abs(x-float(y)) for x,y in zip(sorted(values[i:i+2]),row["hz"])))
    assert err <= 5e-7
    sample = report["channels"][7 if name == "3c353" else 6]
    p = report["provenance"]
    print(f'{name} full upstream sha256={actual_sha}; primary WCS={p["ctype"]}, {report["frame"]}; '
          f'{p["digest_scope"]} sha256={p["header_sha256"]}')
    print(f'{len(ids)} boundaries: maximum Astropy WCS difference {err:.9g} Hz; '
          f'all {len(ids)-1} native mappings agree; display {sample["index"]} -> {sample["native_channels_1_based"]}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vla_hdr",type=Path)
    parser.add_argument("hi4pi_fits",type=Path)
    args=parser.parse_args()
    print(f"Astropy {astropy.__version__}; NumPy {np.__version__}")
    run("3c353",args.vla_hdr,"f367d7c3c4e5a3ca35a329b8d55a989e75a4cbd2bb8586dc2e60063fd2383a4b")
    run("hi4pi",args.hi4pi_fits,"010d3ef026fa9c363f1b7c5cb4fe13b91587128f40066af57eac2ec6fbf946a7")
