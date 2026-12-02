"""V0. Compare both root table records to the PVD and the root's own entry."""
import json
from pathlib import Path
import sys


def probe(file):
    raw = Path(file).read_bytes()
    block = 2048
    pvd = raw[16 * block:17 * block]
    if pvd[:7] != b"\x01CD001\x01":
        raise ValueError("probe requires primary descriptor at sector 16")
    root = int.from_bytes(pvd[158:162], "little")
    extents = {"PVD": root}
    for label, offset, order in (("L", 140, "little"), ("M", 148, "big")):
        address = int.from_bytes(pvd[offset:offset + 4], order) * block
        extents[label] = int.from_bytes(raw[address + 2:address + 6], order)
    extents["directory-self"] = int.from_bytes(raw[root * block + 2:root * block + 6], "little")
    return {"root_extent_lba": extents, "agree": len(set(extents.values())) == 1}


if __name__ == "__main__":
    result = probe(sys.argv[1])
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["agree"] else 1)
