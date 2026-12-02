"""Optional provenance tool. Requires puzpy 0.7.0. Writes only into provided directory."""
import hashlib
import json
from pathlib import Path
import sys
import puz


def build(version):
    puzzle = puz.Puzzle(version)
    puzzle.width = puzzle.height = 3
    puzzle.title = "Coin café" if version != "2.0" else "街角 · Café"
    puzzle.author = "Grid Probate"
    puzzle.copyright = ""
    puzzle.solution = ".ATERANET"
    puzzle.fill = ".A-------"
    puzzle.clues = ["Preposition on a map", "Second-person form of be", "Cheap trinkets",
                    "A stretch of history", "Half an em", "Goalie's mesh"]
    puzzle.notes = "The opening square is blocked."
    puzzle.extensions[b"GEXT"] = bytes([0, 128, 0, 0, 0, 0, 0, 0, 0])
    puzzle.preamble = b"GP\r\n"
    return puzzle


def main(directory):
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    for version in ("1.2", "1.3", "2.0"):
        file = target / ("corner-" + version + ".puz")
        build(version).save(str(file))
        readback = puz.read(str(file))
        numbering = readback.clue_numbering()
        data = file.read_bytes()
        print(json.dumps(dict(file=file.name, title=readback.title, bytes=len(data),
                              sha256=hashlib.sha256(data).hexdigest(),
                              global_cksum=readback.global_cksum(), cib=readback.header_cksum(),
                              across=[c["num"] for c in numbering.across],
                              down=[c["num"] for c in numbering.down]), ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
