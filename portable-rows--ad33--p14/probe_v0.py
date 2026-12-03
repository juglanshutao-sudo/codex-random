"""Small independent wire-format experiment. Run from the project root."""
import json
import struct

import pyroaring

pack = struct.pack
fixtures = {
    "array": ([1, 65535], pack("<IIHHIHH", 12346, 1, 0, 1, 16, 1, 65535)),
    "bitmap": (range(0, 16384, 2), pack("<IIHHI", 12346, 1, 0, 8191, 16)
               + b"\x55" * 2048 + bytes(6144)),
    "run": (range(65530, 65536), pack("<IBHHHHH", 12347, 1, 0, 5, 1, 65530, 5)),
}
observations = []
for name, (values, wire) in fixtures.items():
    native = pyroaring.BitMap.deserialize(wire)
    assert list(native) == list(values)
    native.run_optimize()
    emitted = native.serialize()
    # For these chosen distributions the native representation is deterministic.
    assert emitted == wire
    observations.append(dict(name=name, size=len(emitted), header=emitted[:16].hex(),
                             cardinality=len(native), first=native.min(), last=native.max()))
print(json.dumps(dict(pyroaring=pyroaring.__version__, croaring=pyroaring.__croaring_version__,
                      fixtures=observations), indent=2))
