"""Make a deterministic miniature two-night cooled-camera session (original synthetic data)."""
import argparse
import math
import random
import struct
from pathlib import Path


def card(key, value):
    if isinstance(value, str):
        literal = "'" + value.replace("'", "''") + "'"
    elif isinstance(value, bool):
        literal = ("T" if value else "F").rjust(20)
    else:
        literal = str(value).rjust(20)
    return (f"{key:<8}= {literal}").ljust(80).encode("ascii")


def image(path, values, seed, mode):
    w, h = 48, 32
    rng = random.Random(seed)
    header = [( "SIMPLE", True), ("BITPIX", 16), ("NAXIS", 2), ("NAXIS1", w), ("NAXIS2", h)]
    header += values
    raw = b"".join(card(k, v) for k, v in header) + b"END".ljust(80)
    raw += b" " * (-len(raw) % 2880)
    pixels = bytearray()
    for y in range(h):
        for x in range(w):
            signal = 700 + (x % 4) + rng.gauss(0, 3)
            if mode == "dark":
                signal += 10 + 380 * ((x, y) in {(13, 8), (32, 21)})
            if mode == "flat":
                signal += 11000 - 2 * ((x - 24)**2 + (y - 16)**2)
            if mode == "light":
                signal += sum(2200 * math.exp(-((x-a)**2 + (y-b)**2) / 4)
                              for a, b in [(7, 10), (41, 18), (20, 22)])
            pixels.extend(struct.pack(">h", round(signal)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw + pixels + bytes(-len(pixels) % 2880))


def build(root):
    base = {"INSTRUME": "CCD-A/West", "XBINNING": 1, "YBINNING": 1,
            "GAIN": 100, "OFFSET": 20, "OPTTRAIN": "RC8/reducer A", "CCD-TEMP": -10.0}
    rows = [
        ("lights/night-1/L001.fits", "LIGHT FRAME", "Red", 60, {}, 1),
        ("lights/night-2/L002.fit", "LIGHT FRAME", "Blue", 120, {}, 2),
        ("lights/night-2/L003.fts", "LIGHT FRAME", "B", 120, {}, 3),
        ("masters/common/M001.fits", "MASTER BIAS", None, 0, {}, 4),
        ("masters/common/M002.fits", "MASTER DARK", None, 60, {}, 5),
        ("masters/common/M003.fits", "MASTER FLAT", "R", 1.5, {}, 6),
        ("masters/gaps/M004.fits", "MASTER DARK", None, 120, {"CCD-TEMP": -4}, 7),
        ("masters/gaps/M005.fits", "MASTER FLAT", "B", 2.4, {"YBINNING": None}, 8),
        ("masters/repaired/M006.fits", "MASTER DARK", None, "120000 ms", {"CCD-TEMP": "-10 C"}, 9),
        ("masters/repaired/M007.fits", "MASTER FLAT", "Blue", 2.4, {}, 10),
        ("masters/tie/M008.fits", "MASTER DARK", None, 120, {}, 11),
    ]
    for name, kind, filt, exp, changes, seed in rows:
        values = {**base, "IMAGETYP": kind, "EXPTIME": exp, "FILTER": filt,
                  "DATE-OBS": "2025-11-12T22:00:00" if "night-2" in name else "2025-11-11T21:00:00",
                  **changes}
        if seed == 3:
            values["CAMERA"] = values.pop("INSTRUME")
        image(root / name, [(k, v) for k, v in values.items() if v is not None], seed,
              ("light" if kind.startswith("LIGHT") else kind.split()[-1].lower()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    build(parser.parse_args().directory)
