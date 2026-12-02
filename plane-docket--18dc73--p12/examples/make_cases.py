"""Generate tiny, complete TIFFs with explicitly controlled mappings and page marker pixels."""
from pathlib import Path
import struct
from xml.etree import ElementTree as ET

NS = "http://www.openmicroscopy.org/Schemas/OME/2016-06"


def metadata(order, z, t, c, tags, uuid=None, samples=1, image="Image:0"):
    root = ET.Element("OME", {"xmlns": NS})
    if uuid:
        root.set("UUID", uuid)
    img = ET.SubElement(root, "Image", ID=image)
    pix = ET.SubElement(img, "Pixels", ID="Pixels:0", DimensionOrder=order, Type="uint8",
                        SizeX="1", SizeY="1", SizeZ=str(z), SizeT=str(t), SizeC=str(c))
    for i in range(c // samples):
        ET.SubElement(pix, "Channel", ID=f"Channel:0:{i}", SamplesPerPixel=str(samples))
    for attrs in tags:
        attrs = attrs.copy()
        target = attrs.pop("uuid", None)
        name = attrs.pop("file", None)
        tag = ET.SubElement(pix, "TiffData", {k: str(v) for k, v in attrs.items()})
        if target:
            ET.SubElement(tag, "UUID", {"FileName": name} if name is not None else {}).text = target
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def write(path, xml, n, endian="<", big=False):
    """8-bit grey, uncompressed, one strip per IFD. Pixel k identifies physical page k."""
    def pack(fmt, *args):
        return struct.pack(endian + fmt, *args)
    width, count_fmt, offset_fmt = (8, "Q", "Q") if big else (4, "H", "I")
    entry_fmt = "HH" + ("Q" if big else "I")
    header_size = 16 if big else 8
    doc = xml + b"\0"
    desc = header_size
    first = (desc + len(doc) + 1) // 2 * 2
    head = (b"II" if endian == "<" else b"MM")
    head += pack("HHHQ", 43, 8, 0, first) if big else pack("HI", 42, first)
    data = bytearray(head + doc + bytes(first - desc - len(doc)))
    for k in range(n):
        offset = len(data)
        count = 10 if k == 0 else 9
        pixel = offset + len(pack(count_fmt, 0)) + count * (4+width*2) + width
        entries = [(256, 4, 1, 1), (257, 4, 1, 1), (258, 3, 1, 8), (259, 3, 1, 1),
                   (262, 3, 1, 1), (273, 4, 1, pixel), (277, 3, 1, 1),
                   (278, 4, 1, 1), (279, 4, 1, 1)]
        if k == 0:
            entries.append((270, 2, len(doc), desc))
        data += pack(count_fmt, count)
        for tag, typ, num, val in sorted(entries):
            field = pack(offset_fmt if typ == 2 else {3: "H", 4: "I"}[typ], val)
            data += pack(entry_fmt, tag, typ, num) + field.ljust(width, b"\0")
        data += pack(offset_fmt, pixel + 2 if k < n - 1 else 0)
        data.extend((k % 256, 0))
    path.write_bytes(data)


def make_cases(directory):
    examples = [
        ("ordered", "XYZTC", 3, 2, 2, [{}], 14),
        ("sparse", "XYCTZ", 4, 3, 2, [{"PlaneCount": 10}], 10),
        ("skip", "XYZTC", 4, 2, 3, [{"IFD": 3, "PlaneCount": 5}], 8),
        ("reverse", "XYZTC", 1, 6, 1, [{"IFD": k, "FirstT": 5-k} for k in range(6)], 6),
        ("conflict", "XYZTC", 2, 1, 1, [{"IFD": 0}, {"IFD": 1}], 2),
    ]
    for name, order, z, t, c, tags, n in examples:
        write(directory / f"{name}.ome.tif", metadata(order, z, t, c, tags), n)


if __name__ == "__main__":
    make_cases(Path(__file__).resolve().parent)
