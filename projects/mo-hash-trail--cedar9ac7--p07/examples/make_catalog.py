"""Build the hand-indexed eight-entry catalog in either byte order, without gettext."""
import argparse
import struct
from pathlib import Path

ENTRIES = (
    (b"", b"Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=2; plural=(n > 1);\n"),
    (b"Close", b"Fermer"), (b"Colour", b"Couleur"), (b"Open", b"Ouvrir"),
    (b"Print", b"Imprimer"), (b"Quit", b"Quitter"),
    (b"file\0files", b"fichier\0fichiers"), (b"menu\x04Open", b"Ouvrir le menu"),
)
SLOTS = (1, 3, 8, 5, 7, 4, 0, 0, 6, 0, 0, 0, 2)


def build(endian="<", entries=ENTRIES, slots=SLOTS):
    n = len(entries)
    orig = 28
    trans = orig + n*8
    table = trans + n*8
    start = table + len(slots)*4
    pool = bytearray()
    descriptors = bytearray()
    for column in (0, 1):
        for pair in entries:
            value = pair[column]
            descriptors.extend(struct.pack(endian + "2I", len(value), start + len(pool)))
            pool.extend(value + b'\0')
    header = struct.pack(endian + "7I", 0x950412de, 0, n, orig, trans, len(slots), table)
    return header + descriptors + struct.pack(endian + f"{len(slots)}I", *slots) + pool


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--big", action="store_true")
    parser.add_argument("--no-hash", action="store_true")
    args = parser.parse_args()
    args.output.write_bytes(build(">" if args.big else "<", slots=() if args.no_hash else SLOTS))
