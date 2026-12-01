"""Frozen technical probe on a separately generated, preambled 3x3 fixture."""
from pathlib import Path
import json
import struct
from checksum import over_ranges, text_slices, unmask
from geometry import map_slots


def run():
    data = Path("samples/corner-1.3.puz").read_bytes()
    header = data.index(b"ACROSS&DOWN")-2
    cib = (header+44, header+52)
    solution = (cib[1], cib[1]+9)
    fill = (solution[1], solution[1]+9)
    pos = fill[1]
    fields = []
    for role in ["title", "author", "copyright"] + ["clue"]*6 + ["notes"]:
        end = data.index(b"\0", pos)
        fields.append(dict(offset=pos, nul=end, role=role, text=data[pos:end].decode("latin1")))
        pos = end+1
    text_ranges = list(text_slices(fields, (1, 3)))
    split = [over_ranges(data, ranges) for ranges in [[cib], [solution], [fill], text_ranges]]
    assert split == [unmask(data, header, i) for i in range(4)]
    grand = over_ranges(data, [cib, solution, fill] + text_ranges)
    assert grand == struct.unpack_from("<H", data, header)[0] == 19894
    _, entries, matches = map_slots(data[slice(*solution)], 3, 3, fields[3:-1])
    names = [e["id"] for e in entries]
    assert matches and names == ["1A", "1D", "2D", "3A", "3D", "4A"]
    print(json.dumps(dict(header=header, global_sum=grand, masked_components=split,
                          text_byte_ranges=text_ranges, slot_ids=names)))


if __name__ == "__main__":
    run()
