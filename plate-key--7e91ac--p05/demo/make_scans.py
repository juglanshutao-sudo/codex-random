"""Generate original tiny grayscale TIFFs for the hand-labeled training accession."""
import argparse
from pathlib import Path
from struct import pack


def tiff(seed):
    width, height = 64, 48
    tags = [(256, 4, width), (257, 4, height), (258, 3, 8), (259, 3, 1),
            (262, 3, 1), (273, 4, 8+2+9*12+4), (277, 3, 1), (278, 4, height),
            (279, 4, width*height)]
    entries = [pack("<HHII", tag, fmt, 1, val) for tag, fmt, val in tags]
    pixels = bytes((x * seed + (y // 8) * 32) % 256 for y in range(height) for x in range(width))
    return b"II" + pack("<HIH", 42, 8, len(tags)) + b"".join(entries) + bytes(4) + pixels


def make(folder):
    folder.mkdir(parents=True, exist_ok=False)
    names = ["day1/N07__008.tif", "day1/N07__8A.tif", "day2/N07__08a__v2.TIF",
             "day1/N07__10.tif", "day1/N08__08.tif", "day2/N08__8__v1.tif",
             "day2/N08__11.tif", "day2/N08__12.tif", "day2/scan-0042.tif"]
    for index, name in enumerate(names, 1):
        path = folder / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"" if "__11." in name else tiff(index))
    (folder / "day2" / "notes.txt").write_text("Operator sheet, outside scan scope.\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    make(parser.parse_args().destination)
