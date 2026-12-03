"""Compare CLI acceptance, re-publication through OR, and CRoaring recovery."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from pyroaring import BitMap, __version__, __croaring_version__

project = Path(sys.argv[1]).resolve()
print("PyRoaring", __version__, "CRoaring", __croaring_version__)

def official(data):
    try:
        return list(BitMap.deserialize(data))
    except ValueError as exc:
        return str(exc)

def run(*args):
    result = subprocess.run([sys.executable, "-B", str(project / "rows.py"), *map(str, args)],
                            capture_output=True, text=True)
    print("CLI", *args, "exit", result.returncode, "out", repr(result.stdout), "err", repr(result.stderr))
    return result

def pair(first, second, second_length=2):
    cardinality = 3 + second_length + 1
    return struct.pack("<IBHHHHHHH", 12347, 1, 0, cardinality - 1, 2, first, 2, second, second_length)

with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    empty = tmp / "empty.roar"
    empty.write_bytes(BitMap().serialize())
    for label, blob in [("separate", pair(100,106)), ("touching", pair(100,103)),
                        ("overlap", pair(100,102)), ("overflow", pair(100,65535,1))]:
        infile, outfile = tmp / (label + ".roar"), tmp / (label + ".union")
        infile.write_bytes(blob)
        print(label, "wire", blob.hex(), "CRoaring(input)", official(blob))
        run("decode", infile)
        product = run("or", infile, empty, outfile)
        if product.returncode == 0:
            encoded = outfile.read_bytes()
            print("published", encoded.hex(), "CRoaring(output)", official(encoded))
    cross = BitMap([0, 65534, 65535, 65536, 65537, 2**32-1])
    reference = tmp / "cross.roar"
    reference.write_bytes(cross.serialize())
    run("decode", reference)
    run("count", reference, 65535, 65537)
    run("rank", reference, 65536)
    run("select", reference, 5)
    run("select", reference, 6)
