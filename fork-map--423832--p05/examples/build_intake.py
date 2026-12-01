"""Recreate the fictional mixed-condition accession used in the walkthrough."""
from pathlib import Path
import struct
from zipfile import ZipFile, ZipInfo


def side(entries, payload=b""):
    return (struct.pack(">II16sH", 0x51607, 0x20000, b"Mac OS X        ", len(entries))
            + b"".join(struct.pack(">III", *entry) for entry in entries) + payload)


def main():
    notes = {
        "Folio/Coast.txt": b"Coast survey, page six.\n",
        "__MACOSX/Folio/._Coast.txt": side([(9, 50, 32), (2, 82, 5)], bytes(32) + b"ink-6"),
        "Folio/Cliff.txt": b"Cliff profile.\n",
        "Folio/._Cliff.txt": side([(2, 50, 6), (4, 54, 2)], b"abcdef"),
        "Folio/._Inlet.txt": side([(2, 38, 4)], b"tide"),
        "Folio/Tides": b"Table\n",
        "Folio/._Tides": side([(2, 38, 0)])[:32],
        "Folio/Harbor": b"Index\n",
        "Folio/._Harbor": side([]),
        "__MACOSX/Folio/._Harbor": side([]),
    }
    with ZipFile(Path(__file__).with_name("folio-intake.zip"), "w") as archive:
        for name, payload in notes.items():
            info = ZipInfo(name, (2003, 4, 1, 12, 0, 0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, payload)


if __name__ == "__main__":
    main()
