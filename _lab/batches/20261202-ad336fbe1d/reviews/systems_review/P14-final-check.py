"""Check every pair of six-bit patterns in valid run containers; test fragmentation at representation boundaries."""
from collections import Counter
from itertools import groupby
from pathlib import Path
import struct
import sys
import pyroaring
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from rowset import decode

def by_runs(values):
    if not values:
        return struct.pack("<II", 12346, 0)
    spans = []
    for _, members in groupby(enumerate(values), key=lambda e:e[1]-e[0]):
        chunk = [v for _, v in members]
        spans.append((chunk[0], len(chunk)-1))
    return (struct.pack("<IBHHH", 12347, 1, 65535, len(values)-1, len(spans))
            + b"".join(struct.pack("<HH", a,n) for a,n in spans))

def pair(left, right):
    la, rb = by_runs(left), by_runs(right)
    lref, rref = map(pyroaring.BitMap.deserialize, (la,rb))
    local_a, local_b = map(decode, (la,rb))
    kinds = []
    for op, expected in (("and", lref&rref), ("or",lref|rref), ("diff",lref-rref)):
        local = local_a.operation(local_b, op)
        assert pyroaring.BitMap.deserialize(local.encode()) == expected
        kind = local.entries[65535].kind if local.entries else "empty"
        kinds.append((op, kind, len(expected)))
    return kinds

counts=Counter()
for l in range(64):
    for r in range(64):
        left=[65530+i for i in range(6) if l & (1 << i)]
        right=[65530+i for i in range(6) if r & (1 << i)]
        for op,kind,size in pair(left,right):
            counts[(op,kind)] += 1
print("PASS 4096 operand pairs, 12288 CRoaring result comparisons, highest bucket including uint32 max")
print("result container counts", sorted(counts.items()))
# Both inputs are run containers, with many small islands. Their difference can force each container type.
for n in (4095,4096,4097,8192):
    print("alternating",n,pair(list(range(2*n)),list(range(0,2*n,2))))
print("wide nested",pair(list(range(65536)),list(range(1,65535))))
