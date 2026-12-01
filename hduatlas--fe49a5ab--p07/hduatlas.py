"""Inspect local FITS HDUs and export physical pixel values in FITS image coordinates."""
import argparse
import csv
import json
import math
import os
import re
import struct
import sys
import tempfile
from dataclasses import dataclass
from decimal import Decimal, DecimalException, localcontext
from urllib.parse import quote_from_bytes

BLOCK = 2880
FORMATS = {8: "B", 16: "h", 32: "i", 64: "q", -32: "f", -64: "d"}
FIELDS = {"SIMPLE", "XTENSION", "BITPIX", "NAXIS", "PCOUNT", "GCOUNT", "GROUPS",
          "EXTNAME", "BUNIT", "BSCALE", "BZERO", "BLANK", "ZIMAGE"}


class FitsError(ValueError):
    pass


def padded(size):
    return (size + BLOCK - 1) // BLOCK * BLOCK


def card_value(field, key):
    field = field.lstrip()
    if field.startswith("'"):
        match = re.match(r"'((?:''|[^'])*)'\s*(?:/.*)?$", field)
        if not match:
            raise FitsError(f"invalid quoted {key} value")
        return match[1].replace("''", "'").rstrip()
    token = field.partition("/")[0].strip()
    if token in ("T", "F"):
        return token == "T"
    if re.fullmatch(r"[+-]?\d+", token):
        return int(token)
    if re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[ED][+-]?\d+)?", token):
        return Decimal(token.replace("D", "E"))
    raise FitsError(f"invalid {key} value {token!r}")


def header(f, index):
    fields = {}
    first = True
    while True:
        block = f.read(BLOCK)
        if len(block) != BLOCK:
            raise FitsError(f"HDU {index}: incomplete header block or missing END")
        for pos in range(0, BLOCK, 80):
            try:
                card = block[pos:pos+80].decode("ascii")
            except UnicodeDecodeError as exc:
                raise FitsError(f"HDU {index}: non-ASCII header at byte {f.tell()-BLOCK+pos}") from exc
            if first:
                expected = "SIMPLE" if index == 0 else "XTENSION"
                if card[:10] != f"{expected:<8}= ":
                    raise FitsError(f"HDU {index}: expected {expected} at byte {f.tell()-BLOCK}")
                first = False
            key = card[:8].rstrip()
            if key == "END":
                if card[8:].strip() or block[pos+80:].strip(b" "):
                    raise FitsError(f"HDU {index}: invalid END or header padding")
                return fields
            if key in FIELDS or re.fullmatch(r"NAXIS\d+", key):
                if key in fields or card[8:10] != "= ":
                    raise FitsError(f"HDU {index}: duplicate or malformed {key}")
                fields[key] = card_value(card[10:], key)


def integer(fields, key, default=None):
    value = fields.get(key, default)
    if type(value) is not int:
        raise FitsError(f"{key} must be an integer")
    return value


@dataclass
class HDU:
    index: int
    kind: str
    name: str
    axes: tuple
    bits: int
    start: int
    data: int
    size: int
    fields: dict

    def summary(self):
        return {"index": self.index, "kind": self.kind, "name": self.name,
                "axes": self.axes, "bitpix": self.bits, "header_byte": self.start,
                "data_byte": self.data, "data_bytes": self.size,
                "unit": self.fields.get("BUNIT", ""),
                "bscale": str(self.fields.get("BSCALE", 1)),
                "bzero": str(self.fields.get("BZERO", 0)), "blank": self.fields.get("BLANK")}


def walk(f):
    f.seek(0, os.SEEK_END)
    end = f.tell()
    if end == 0:
        raise FitsError("empty file")
    f.seek(0)
    hdus = []
    while f.tell() < end:
        index, start = len(hdus), f.tell()
        fields = header(f, index)
        kind = fields.get("XTENSION", "PRIMARY")
        if index == 0 and fields.get("SIMPLE") is not True:
            raise FitsError("SIMPLE must be true")
        if not isinstance(kind, str) or not kind:
            raise FitsError(f"HDU {index}: invalid extension type")
        bits = integer(fields, "BITPIX")
        rank = integer(fields, "NAXIS")
        if bits not in FORMATS or not 0 <= rank <= 999:
            raise FitsError(f"HDU {index}: unsupported BITPIX or NAXIS")
        axes = tuple(integer(fields, f"NAXIS{i+1}") for i in range(rank))
        pcount = integer(fields, "PCOUNT", 0 if index == 0 else None)
        gcount = integer(fields, "GCOUNT", 1 if index == 0 else None)
        if any(n < 0 for n in axes) or pcount < 0 or gcount < 1:
            raise FitsError(f"HDU {index}: invalid axes, PCOUNT or GCOUNT")
        groups = fields.get("GROUPS", False)
        if type(groups) is not bool:
            raise FitsError(f"HDU {index}: GROUPS must be logical")
        if groups:
            if index or rank < 2 or axes[0] != 0:
                raise FitsError("invalid random-groups primary array")
            kind = "GROUPS"
        if kind in ("PRIMARY", "IMAGE") and (pcount or gcount != 1):
            raise FitsError(f"HDU {index}: invalid image parameter counts")
        if kind in ("BINTABLE", "TABLE") and (rank != 2 or bits != 8 or gcount != 1):
            raise FitsError(f"HDU {index}: invalid table structure")
        if kind == "BINTABLE" and fields.get("ZIMAGE") is True:
            kind = "COMPRESSED_IMAGE"
        name = fields.get("EXTNAME", "PRIMARY" if index == 0 else "")
        if not isinstance(name, str):
            raise FitsError(f"HDU {index}: EXTNAME must be a string")
        if any(type(fields.get(key, 0)) not in (int, Decimal) for key in ("BSCALE", "BZERO")):
            raise FitsError(f"HDU {index}: BSCALE and BZERO must be numeric")
        if not isinstance(fields.get("BUNIT", ""), str):
            raise FitsError(f"HDU {index}: BUNIT must be a string")
        if "BLANK" in fields:
            blank = integer(fields, "BLANK")
            low, high = (0, 255) if bits == 8 else (-(1 << (abs(bits)-1)), (1 << (abs(bits)-1))-1)
            if bits < 0 or not low <= blank <= high:
                raise FitsError(f"HDU {index}: BLANK outside integer storage range")
        count = math.prod(axes[1:] if groups else axes) if rank else 0
        size = abs(bits) // 8 * gcount * (pcount + count)
        data = f.tell()
        following = data + padded(size)
        if following > end:
            raise FitsError(f"HDU {index}: incomplete payload or data padding at byte {end}")
        hdus.append(HDU(index, kind, name, axes, bits, start, data, size, fields))
        f.seek(following)
    return hdus


def select(hdus, selector):
    if re.fullmatch(r"[0-9]+", selector):
        i = int(selector)
        if i < len(hdus):
            return hdus[i]
    else:
        matches = [h for h in hdus if h.name.casefold() == selector.casefold()]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise FitsError(f"multiple HDUs named {selector!r}; select an index")
    raise FitsError(f"no HDU {selector!r}; use inspect to list HDUs")


def check_window(h, x1, y1, x2, y2):
    if h.kind not in ("IMAGE", "PRIMARY") or len(h.axes) != 2:
        raise FitsError(f"HDU {h.index} is {h.kind} with {len(h.axes)} axes; select a 2-D image")
    width, height = h.axes
    if not (1 <= x1 <= x2 <= width and 1 <= y1 <= y2 <= height):
        raise FitsError(f"window outside 1..{width} by 1..{height}, or reversed corners")


def window_chunks(f, h, x1, y1, x2, y2):
    itemsize = abs(h.bits) // 8
    for y in range(y1, y2+1):
        f.seek(h.data + ((y-1)*h.axes[0] + x1-1) * itemsize)
        for x in range(x1, x2+1, 4096):
            count = min(4096, x2-x+1)
            data = f.read(count * itemsize)
            if len(data) != count * itemsize:
                raise FitsError(f"short pixel read at ({x},{y})")
            yield x, y, data


def pixel_rows(f, h, x1, y1, x2, y2):
    check_window(h, x1, y1, x2, y2)
    scale = h.fields.get("BSCALE", 1)
    zero = h.fields.get("BZERO", 0)
    blank = h.fields.get("BLANK")
    if h.bits < 0:
        scale, zero = float(scale), float(zero)
        if not (math.isfinite(scale) and math.isfinite(zero)):
            raise FitsError("floating image scaling exceeds binary64 range")
    unit = h.fields.get("BUNIT", "")
    fmt = struct.Struct(">" + FORMATS[h.bits])
    with localcontext() as ctx:
        if h.bits > 0 and (isinstance(scale, Decimal) or isinstance(zero, Decimal)):
            # Integer storage has at most 20 significant decimal digits.
            # Align the least significant decimal places before the addition.
            coefficients = [Decimal(value) for value in (scale, zero) if value]
            if coefficients:
                low = min(value.as_tuple().exponent for value in coefficients)
                high = max(value.adjusted() for value in coefficients) + 21
                required = max(1, high-low+1)
                if required > 10000:
                    raise FitsError("integer scaling exceeds 10000-digit exact arithmetic limit")
                ctx.prec = required
        for x, y, data in window_chunks(f, h, x1, y1, x2, y2):
            for dx, (stored,) in enumerate(fmt.iter_unpack(data)):
                if stored == blank:
                    value, status = "", "blank"
                elif h.bits < 0 and math.isnan(stored):
                    value, status = "", "nan"
                else:
                    value = stored * scale + zero
                    status = "ok"
                    if h.bits < 0 and not math.isfinite(value):
                        if math.isnan(value):
                            value, status = "", "nan"
                        else:
                            status = "infinite"
                yield h.index, x+dx, y, stored, value, status, unit


def stamp_header(f, h, window):
    x1, y1, x2, y2 = window

    def card(key, literal):
        field = literal.ljust(20) if literal.startswith("'") else literal.rjust(20)
        return f"{key:<8}= {field}".ljust(80).encode("ascii")

    cards = [card("SIMPLE", "T"), card("BITPIX", str(h.bits)), card("NAXIS", "2"),
             card("NAXIS1", str(x2-x1+1)), card("NAXIS2", str(y2-y1+1))]
    # Preserve original card representation (including D exponents and quoted unit strings).
    # Observation metadata here comes from the selected HDU only.
    keep = {"BSCALE", "BZERO", "BLANK", "BUNIT", "OBJECT", "TELESCOP", "INSTRUME",
            "KEPLERID", "FILTER", "EXPTIME", "DATE-OBS"}
    f.seek(h.start)
    continuation = False
    while f.tell() < h.data:
        block = f.read(BLOCK)
        if len(block) != BLOCK:
            raise FitsError("source header changed during export")
        for pos in range(0, BLOCK, 80):
            raw = block[pos:pos+80]
            key = raw[:8].decode("ascii").strip()
            if key == "END":
                break
            if key in keep or (continuation and key == "CONTINUE"):
                cards.append(raw)
                continuation = bool(re.match(rb" *'(?:''|[^'])*&'", raw[10:]))
            else:
                continuation = False
    source_path = getattr(f, "name", None)
    if isinstance(source_path, (str, bytes, os.PathLike)):
        source_name = quote_from_bytes(os.fsencode(os.path.basename(source_path)), safe="._-")
        if len(source_name) <= 68:
            cards.append(card("SRCFILE", f"'{source_name}'"))
        else:
            for i in range(0, len(source_name), 64):
                cards.append(("HISTORY SRCFILE " + source_name[i:i+64]).ljust(80).encode("ascii"))
    cards.extend([card("SRCHDU", str(h.index)),
                  card("WCSNAME", "'Parent image pixels'"),
                  card("WCSAXES", "2")])
    for axis, origin in ((1, x1), (2, y1)):
        cards.extend([card(f"CTYPE{axis}", "'LINEAR'"), card(f"CUNIT{axis}", "'pix'"),
                      card(f"CRPIX{axis}", "1"), card(f"CRVAL{axis}", str(origin)),
                      card(f"CDELT{axis}", "1")])
    cards.append(b"HISTORY HDU Atlas stamp; WCS gives 1-based x,y in the input image.".ljust(80))
    cards.append(b"END".ljust(80))
    header_bytes = b"".join(cards)
    return header_bytes.ljust(padded(len(header_bytes)), b" ")


def write_stamp(f, h, window, path):
    check_window(h, *window)
    if os.path.lexists(path):
        raise FitsError(f"destination already exists: {path}")
    header_bytes = stamp_header(f, h, window)
    directory = os.path.dirname(os.path.abspath(path))
    # Link only after a complete write, and fail atomically if the destination already exists.
    out = tempfile.NamedTemporaryFile(dir=directory, prefix=".hduatlas-", delete=False)
    try:
        with out:
            out.write(header_bytes)
            for _, _, chunk in window_chunks(f, h, *window):
                out.write(chunk)
            out.write(bytes(-out.tell() % BLOCK))
        os.link(out.name, path)
    finally:
        os.unlink(out.name)


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    inspect = commands.add_parser("inspect", help="list HDUs, on-disk offsets and dimensions")
    inspect.add_argument("file")
    inspect.add_argument("--json", action="store_true")
    for action, coords in (("pixel", ("x", "y")), ("cutout", ("x1", "y1", "x2", "y2"))):
        command = commands.add_parser(action, help="export CSV in one-based image coordinates")
        command.add_argument("file")
        command.add_argument("hdu", help="zero-based HDU index or unique EXTNAME")
        for coord in coords:
            command.add_argument(coord, type=int, help="one-based inclusive FITS coordinate")
        if action == "cutout":
            command.add_argument("--fits", metavar="NEW_FILE",
                                 help="create a standalone image with a parent pixel-coordinate WCS")
    args = parser.parse_args(argv)
    with open(args.file, "rb") as f:
        hdus = walk(f)
        if args.action == "inspect":
            if args.json:
                print(json.dumps([h.summary() for h in hdus], indent=2))
            else:
                writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
                writer.writerow(["HDU", "TYPE", "NAME", "AXES", "BITPIX", "HEADER", "DATA", "BYTES", "UNIT"])
                for h in hdus:
                    writer.writerow([h.index, h.kind, h.name, "x".join(map(str, h.axes)) or "-",
                                     h.bits, h.start, h.data, h.size, h.fields.get("BUNIT", "")])
            return
        h = select(hdus, args.hdu)
        window = ((args.x, args.y, args.x, args.y) if args.action == "pixel"
                  else (args.x1, args.y1, args.x2, args.y2))
        if args.action == "cutout" and args.fits is not None:
            write_stamp(f, h, window, args.fits)
            return
        rows = pixel_rows(f, h, *window)
        first = next(rows)
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["hdu", "x", "y", "stored", "physical", "status", "unit"])
        writer.writerow(first)
        writer.writerows(rows)


if __name__ == "__main__":
    try:
        run()
    except BrokenPipeError:
        sys.exit(1)
    except (OSError, ValueError, DecimalException) as exc:
        sys.exit(f"hduatlas: {exc}")
