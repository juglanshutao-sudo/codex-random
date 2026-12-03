"""Recreate the fixtures from explicit wire layouts, independently of the reader."""
from base64 import b64encode
from pathlib import Path
import struct
from xml.etree import ElementTree as ET

OUT = Path(__file__).resolve().parent


def document(filename, tables):
    root = ET.Element("VOTABLE", xmlns="http://www.ivoa.net/xml/VOTable/v1.3", version="1.5")
    resource = ET.SubElement(root, "RESOURCE")
    for identifier, fields, records in tables:
        table = ET.SubElement(resource, "TABLE", ID=identifier, nrows=str(len(records)))
        for name, dtype, dims in fields:
            attrs = {"ID": name, "name": name, "datatype": dtype}
            if dims:
                attrs["arraysize"] = dims
            ET.SubElement(table, "FIELD", attrs)
        binary = ET.SubElement(ET.SubElement(table, "DATA"), "BINARY2")
        stream = ET.SubElement(binary, "STREAM", encoding="base64")
        stream.text = b64encode(b"".join(records)).decode()
    ET.indent(root)
    ET.ElementTree(root).write(OUT / filename, encoding="utf-8", xml_declaration=True)


def main():
    pack = struct.pack
    official = [
        ("aString", "char", "10"), ("aShort", "short", ""),
        ("varInts", "int", "*"), ("Floats", "float", "3"),
    ]
    fruit = [
        pack(">B10shi5i3f", 0x40, b"Apple", 0, 5, 1, 2, 4, 8, 16, 1.62, 4.56, 3.44),
        pack(">B10shi3i3f", 0, b"Orange", 15, 3, 23, -11, 9, 2.33, 4.66, 9.53),
    ]
    document("ivoa-figure4.vot", [("figure4", official, fruit)])
    fields = [
        ("source_id","long",""), ("ra","double",""), ("dec","double",""),
        ("band","char","2"), ("good","boolean",""), ("flags","bit","9"),
        ("visit","short",""), ("flux","float","*"), ("snr","float",""),
    ]
    meta = [("run","short","")]
    records = [
        # Flags in BOTH bytes. Nonempty physical flux in a null cell.
        pack(">2s q dd 2s c 2s h i 2f f", b"\x01\x80", 101, 12.5, -8.0,
             b"g", b"T", b"\x80\x80", 1, 2, 99.0, 98.0, 88.0),
        pack(">2s q dd 2s c 2s h i f", b"\x00\x00", 102, 13.5, -8.5,
             b"r", b"F", b"\x01\x00", 2, 0, 6.25),
        pack(">2s q dd 2s c 2s h i 3f f", b"\x00\x00", 103, 14.5, -9.0,
             b"i", b"T", b"\x40\x00", 3, 3, 1.5, -0.5, 4.0, 3.5),
    ]
    document("survey.vot", [("exposure", meta, [pack(">Bh", 0, 43)]), ("stars",fields,records)])


if __name__ == "__main__":
    main()
