"""Publish two native files, operate via CLI, and reopen all three outputs in CRoaring."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import pyroaring

from rowset import LIMIT, WIDTH, decode

CLI = Path(__file__).resolve().with_name("rows.py")


def native(spans):
    bitmap = pyroaring.BitMap()
    for start, end in spans:
        bitmap.add_range(start, end)
    bitmap.run_optimize()
    return bitmap


def main():
    left = native([(100, 103), (106, 110), (WIDTH-4, WIDTH+7), (3*WIDTH, 3*WIDTH+60)])
    right = native([(103, 106), (108, 115), (WIDTH, WIDTH+10), (LIMIT-3, LIMIT)])
    outcomes = []
    with TemporaryDirectory() as name:
        temp = Path(name)
        (temp / "left.roar").write_bytes(left.serialize())
        (temp / "right.roar").write_bytes(right.serialize())
        for op, wanted in (("and", left & right), ("or", left | right), ("diff", left - right)):
            subprocess.run([sys.executable, "-B", CLI, op, "left.roar", "right.roar", "result.roar"],
                           cwd=temp, check=True)
            wire = (temp / "result.roar").read_bytes()
            native_file = pyroaring.BitMap.deserialize(wire)
            own_file = decode(wire)
            assert list(wanted) == list(native_file) == list(own_file)
            for i, row in enumerate(native_file):
                assert own_file.rank(own_file.select(i)) == i+1 and own_file.select(i) == row
            outcomes.append(dict(op=op, cardinality=own_file.size, file_bytes=len(wire),
                                 members=list(native_file), sha256=hashlib.sha256(wire).hexdigest()))
    print(json.dumps(dict(pyroaring=pyroaring.__version__, croaring=pyroaring.__croaring_version__,
                          operations=outcomes), indent=2))


if __name__ == "__main__":
    main()
