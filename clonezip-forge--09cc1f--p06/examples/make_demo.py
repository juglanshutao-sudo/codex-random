"""Generate a fictional split set from original byte strings. No game ROMs."""
import argparse
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
import zlib

PARENT = b"Clockwork observatory / shared tile\n" * 37
ALIAS = b"Clockwork observatory / alpha mask\n" * 47
CHILD = b"Clockwork observatory / child boots\n" * 73
WRONG = b"Clockwork observatory / wrong boots\n" * 73
EXTRA = b"The parent owns this exclusive chip.\n"


def rom(node, name, data, **extra):
    ET.SubElement(node, "rom", name=name, size=str(len(data)),
                  crc=f"{zlib.crc32(data):08x}", sha1=hashlib.sha1(data).hexdigest(), **extra)


def make_zip(path, members):
    with zipfile.ZipFile(path, "w") as out:
        for name, data in members.items():
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            out.writestr(entry, data)


def create(directory):
    directory.mkdir(parents=True)
    root = ET.Element("mame", build="fixture-1")
    parent = ET.SubElement(root, "machine", name="clock")
    rom(parent, "tiles-p.u4", PARENT)
    rom(parent, "pattern.u8", ALIAS)
    rom(parent, "parent-only.u7", EXTRA)
    child = ET.SubElement(root, "machine", name="clockj", cloneof="clock", romof="clock")
    rom(child, "boot.u2", CHILD)
    rom(child, "tiles-j.u4", PARENT, merge="tiles-p.u4")
    rom(child, "pattern.u8", ALIAS, merge="pattern.u8")
    ET.SubElement(child, "device_ref", name="fixture_cpu")
    ET.SubElement(root, "machine", name="fixture_cpu", isdevice="yes", runnable="no")
    ET.indent(root)
    ET.ElementTree(root).write(directory / "list.xml", encoding="utf-8", xml_declaration=True)
    make_zip(directory / "clock.zip", {"tiles-p.u4": PARENT, "blue-label.bin": ALIAS, "parent-only.u7": EXTRA})
    make_zip(directory / "clockj.zip", {"boot.u2": CHILD, "pattern.u8": WRONG})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    create(parser.parse_args().directory)
