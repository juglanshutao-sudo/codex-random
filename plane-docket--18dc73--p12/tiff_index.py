"""Read the top-level TIFF IFD chain and first ImageDescription without decoding pixels."""
from dataclasses import dataclass
from pathlib import Path
import struct
from xml.etree import ElementTree as ET

NS = "{http://www.openmicroscopy.org/Schemas/OME/2016-06}"
MAX_PAGES = 500_000
MAX_XML = 32 * 1024 * 1024


class FormatError(ValueError):
    pass


@dataclass
class Tiff:
    path: Path
    pages: list
    root: ET.Element

    @property
    def uuid(self):
        return self.root.get("UUID")


def read_tiff(path):
    with path.open("rb") as f:
        size = f.seek(0, 2)

        def read_at(offset, length):
            if offset < 0 or offset + length > size:
                raise FormatError("TIFF offset or length outside file")
            f.seek(offset)
            data = f.read(length)
            if len(data) != length:
                raise FormatError("truncated TIFF")
            return data

        header = read_at(0, 8)
        order = {b"II": "<", b"MM": ">"}.get(header[:2])
        if not order:
            raise FormatError("unknown TIFF byte order")

        def uint(raw):
            return int.from_bytes(raw, "little" if order == "<" else "big")

        magic = uint(header[2:4])
        if magic == 42:
            offsize, countsize, entrysize, entry = 4, 2, 12, struct.Struct(order + "HHI4s")
            offset = uint(header[4:8])
        elif magic == 43 and uint(header[4:6]) == 8 and uint(header[6:8]) == 0:
            offsize, countsize, entrysize, entry = 8, 8, 20, struct.Struct(order + "HHQ8s")
            offset = uint(read_at(8, 8))
        else:
            raise FormatError("unknown TIFF or BigTIFF header")
        seen, pages, xml = set(), [], None
        while offset:
            if offset in seen or len(seen) >= MAX_PAGES:
                raise FormatError("cyclic IFD chain or page limit exceeded")
            seen.add(offset)
            count = uint(read_at(offset, countsize))
            if count > 65535:
                raise FormatError("IFD entry limit exceeded")
            entries = read_at(offset + countsize, count * entrysize)
            values = {}
            for tag, typ, num, value in entry.iter_unpack(entries):
                if tag == 270 and not pages:
                    if xml is not None or typ != 2 or not 0 < num <= MAX_XML:
                        raise FormatError("invalid first IFD ImageDescription")
                    payload = value[:num] if num <= offsize else read_at(uint(value), num)
                    xml = payload.rstrip(b"\0")
                elif tag in (256, 257, 277):
                    if tag in values or typ not in (3, 4, 16) or num != 1:
                        raise FormatError(f"invalid or duplicate TIFF scalar tag {tag}")
                    n = {3: 2, 4: 4, 16: 8}[typ]
                    raw = value[:n] if n <= offsize else read_at(uint(value), n)
                    values[tag] = uint(raw)
            if not values.get(256) or not values.get(257):
                raise FormatError("IFD is missing valid width or height")
            pages.append((values[256], values[257], values.get(277, 1)))
            offset = uint(read_at(offset + countsize + len(entries), offsize))

    if not xml:
        raise FormatError("missing OME ImageDescription")
    try:
        root = ET.fromstring(xml)
    except (ET.ParseError, LookupError) as error:
        raise FormatError(f"invalid OME XML: {error}") from error
    if root.tag != NS + "OME":
        raise FormatError("expected OME 2016-06 metadata")
    return Tiff(path, pages, root)
