"""A narrow primary-image FITS reader/writer for a monochrome ADU pipeline."""
from pathlib import Path
import math
import os
import re

import numpy as np

BLOCK = 2880
TYPES = {8: "u1", 16: ">i2", 32: ">i4", -32: ">f4", -64: ">f8"}


def parse_value(field):
    text = field.lstrip()
    if text.startswith("'"):
        match = re.match(r"'((?:''|[^'])*)'", text)
        if not match:
            raise ValueError("unclosed FITS string")
        return match[1].replace("''", "'").rstrip()
    value = text.partition("/")[0].strip()
    if value in ("T", "F"):
        return value == "T"
    try:
        return int(value)
    except ValueError:
        try:
            return float(value.replace("D", "E"))
        except ValueError:
            return value


def read_image(path):
    path = Path(path)
    header = {}
    with path.open("rb") as stream:
        ended = False
        while not ended:
            block = stream.read(BLOCK)
            if len(block) != BLOCK:
                raise ValueError(f"{path}: incomplete FITS header")
            for i in range(0, BLOCK, 80):
                card = block[i:i+80].decode("ascii")
                key = card[:8].strip()
                if key == "END":
                    ended = True
                    break
                if card[8:10] == "= ":
                    header[key] = parse_value(card[10:])
        if header.get("SIMPLE") is not True or header.get("NAXIS") != 2:
            raise ValueError(f"{path}: requires a 2D primary FITS image")
        if header.get("GROUPS") or header.get("BITPIX") not in TYPES:
            raise ValueError(f"{path}: unsupported FITS organization or BITPIX")
        width, height = header.get("NAXIS1"), header.get("NAXIS2")
        if any(type(n) is not int or n < 1 for n in (width, height)):
            raise ValueError(f"{path}: invalid image axes")
        dtype = np.dtype(TYPES[header["BITPIX"]])
        count = width * height
        expected = count * dtype.itemsize
        if os.fstat(stream.fileno()).st_size - stream.tell() < expected:
            raise ValueError(f"{path}: truncated pixel array")
        raw = np.fromfile(stream, dtype=dtype, count=count).reshape(height, width)
    scale, zero = header.get("BSCALE", 1), header.get("BZERO", 0)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (scale, zero)):
        raise ValueError(f"{path}: invalid BSCALE/BZERO")
    image = raw.astype(np.float64)
    if header["BITPIX"] > 0 and "BLANK" in header:
        image[raw == header["BLANK"]] = np.nan
    image *= scale
    image += zero
    return image, header


def make_card(key, value):
    if isinstance(value, bool):
        field = f"{'T' if value else 'F':>20}"
    elif isinstance(value, str):
        field = "'" + value.replace("'", "''") + "'"
    else:
        field = f"{value:>20}"
    card = f"{key:<8}= {field}"
    if len(key) > 8 or len(card) > 80:
        raise ValueError(f"FITS header card too long: {key}")
    return card.ljust(80).encode("ascii")


def write_image(path, data, *, bitpix=-64, metadata=None):
    """With positive bitpix, data must already contain encoded integer values."""
    height, width = data.shape
    header = dict(SIMPLE=True, BITPIX=bitpix, NAXIS=2, NAXIS1=width, NAXIS2=height)
    header.update(metadata or {})
    cards = b"".join(make_card(k, v) for k, v in header.items()) + b"END".ljust(80)
    raw = np.asarray(data, dtype=TYPES[bitpix]).tobytes()
    with Path(path).open("xb") as stream:
        stream.write(cards + b" " * (-len(cards) % BLOCK))
        stream.write(raw + b"\0" * (-len(raw) % BLOCK))
