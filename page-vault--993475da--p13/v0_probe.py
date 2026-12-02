"""Isolate the publication boundary for a single-leaf tree."""
import json
import os
from tempfile import TemporaryFile

from format_pages import PAGE, Corrupt, decode_node, encode_node, read_root, root_image, write_at


def run():
    observations = []
    with TemporaryFile() as file:
        fd = file.fileno()
        write_at(fd, encode_node(2, True, [(b"k", b"old")]), 2 * PAGE)
        os.fsync(fd)
        write_at(fd, root_image(1, 2, 1), PAGE)
        os.fsync(fd)
        write_at(fd, encode_node(3, True, [(b"k", b"new")]), 3 * PAGE)
        os.fsync(fd)
        for stage, prefix, expected in [("data synced", 0, "old"), ("torn slot", 512, "old"),
                                         ("whole slot", PAGE, "new")]:
            write_at(fd, root_image(2, 3, 1)[:prefix], 0)
            os.fsync(fd)
            roots = []
            for slot in range(2):
                try:
                    roots.append(read_root(fd, slot))
                except Corrupt:
                    pass
            gen, address, _ = max(roots)
            _, rows = decode_node(os.pread(fd, PAGE, address * PAGE), address)
            value = rows[0][1].decode()
            assert value == expected
            observations.append({"cut": stage, "generation": gen, "value": value})
    return observations


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
