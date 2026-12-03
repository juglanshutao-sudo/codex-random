"""Recreate examples using factual spectral WCS cards transcribed from the sources."""
import argparse
import sys
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from line_window import render_json
C = D("299792.458")
CONVS = ("radio", "optical", "relativistic")
HI4PI = "https://github.com/astropy/astropy-data/blob/b0396162e2c42ac7c28d52665080925b9e1228e5/tutorials/FITS-cubes/reduced_TAN_C14.fits"
VLA = "https://github.com/radio-astro-tools/spectral-cube/blob/a6128fd58432003fbf51627bb766e80d0038d906/spectral_cube/tests/data/greisen2006.hdr"


def emit(name, line, rest, frame, edges, limits, metadata):
    obj = dict(line=line, rest_hz=rest,
               axis=dict(frame=frame, unit="Hz", edges=list(edges)),
               windows=[dict(name=k, frame=frame, convention=k, km_s=limits) for k in CONVS],
               provenance=metadata)
    (HERE / name).write_text(render_json(obj) + "\n")


def make():
    # Published primary VLA frequency WCS. FITS pixel numbers use origin 1.
    # Group adjacent native channels by selecting a subset of native edges.
    groups = [0, 2, 5, 9, 10, 15, 19, 24, 27, 30, 31, 33, 36, 38, 43, 47, 52, 57, 60, 63]
    edges = [D("1378351174.05") + (D(i) + D("0.5") - 32)*D("97656.25") for i in groups]
    emit("3c353.json", "3C353 · H I 21 cm", D("1420405752"), "TOPOCENT",
         reversed(edges), [8950, 9070],
         dict(source=VLA, wcs="primary", source_header_sha256="f367d7c3c4e5a3ca35a329b8d55a989e75a4cbd2bb8586dc2e60063fd2383a4b", date_obs="1998-09-29", native_channels=63,
              native_edge_indices_descending=groups[::-1],
              transformation="Grouped adjacent native channels; reversed frequency order."))

    # Native half-pixel boundaries of channels 216..234 inclusive (1-based).
    edges = []
    for i in range(216, 236):
        v = (D(i) - D("0.5") - D("225.2033585224447")) * D("2670.899035984071") / 1000
        edges.append(D("1420405751.77") * (1-v/C))
    emit("hi4pi.json", "HI4PI C14 · H I 21 cm", D("1420405751.77"), "LSRK",
         edges, [-8, 12], dict(source=HI4PI, wcs="primary", source_header_sha256="dd65d55db06383c7e3e20c42203d116b1b5786c7305871b32bb06baef9281850", native_fits_channels_1_based=[216, 234],
                                transformation="Linear VRAD bounds converted to frequency."))


def verify_cube(path):
    import hashlib
    from astropy.io import fits
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "010d3ef026fa9c363f1b7c5cb4fe13b91587128f40066af57eac2ec6fbf946a7"
    with fits.open(path) as hdus:
        h = hdus[0].header
        for key in ("OBJECT", "CTYPE3", "SPECSYS", "RESTFRQ", "CRPIX3", "CRVAL3", "CDELT3", "CUNIT3"):
            print(f"{key}={h[key]}")
        print("One observed sightline: FITS spatial pixel (76,78); spectral pixel, brightness_K")
        for i in range(216,235):
            print(i, float(hdus[0].data[i-1,77,75]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-cube", type=Path, help="check original HI4PI FITS and extract one sightline (requires Astropy)")
    args = parser.parse_args()
    if args.verify_cube:
        verify_cube(args.verify_cube)
    else:
        make()
