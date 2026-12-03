"""Bidirectional validation with PyRoaring 1.2.0 (bundled CRoaring 5.2.2)."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pyroaring

from rowset import LIMIT, WIDTH, RowSet, decode

BASE = Path(__file__).resolve().parent
def sha(data):
    return hashlib.sha256(data).hexdigest()

cases = {
    "empty": [],
    "singleton": [LIMIT-1],
    "boundary4095": range(0, 8190, 2),
    "boundary4096": range(0, 8192, 2),
    "boundary4097": range(0, 8194, 2),
    "continuous": range(60000, 80000),
    "sparse": range(0, 20_000 * 65521, 65521),
    "dense": range(0, 40000, 2),
    "mixed": [*range(30), *range(WIDTH, WIDTH + 20000, 2), 3*WIDTH, LIMIT-1],
}
observations = []
for name, values in cases.items():
    ours = RowSet.from_rows(values)
    raw = ours.encode()
    by_native = pyroaring.BitMap.deserialize(raw)
    assert list(by_native) == list(values)
    native = pyroaring.BitMap(values)
    native.run_optimize()
    released = native.serialize()
    restored = decode(released)
    assert list(restored) == list(values)
    assert restored.size == len(native) == len(by_native)
    for k in set([0, len(native)//2, len(native)-1]) if native else []:
        member = restored.select(k)
        assert native[k] == member and native.rank(member) == restored.rank(member) == k+1
    assert restored.count(0, LIMIT) == len(native)
    counts = {kind: sum(c.kind == kind for c in ours.entries.values())
              for kind in ["array", "bitmap", "run"]}
    assert restored.encode() == released  # re-emission of the representation read
    observations.append(dict(case=name, members=ours.size, bytes_local=len(raw),
                             bytes_native=len(released), local_containers=counts,
                             sha_local=sha(raw), sha_native=sha(released)))

with tempfile.TemporaryDirectory() as folder:
    p = Path(folder)
    # Incremental CRoaring insertion leaves a continuous bucket as bitmap.
    native = pyroaring.BitMap(optimize=False)
    for value in [*range(5000), *cases["mixed"]]:
        native.add(value)
    (p/"published.roar").write_bytes(native.serialize())
    with (p/"rows.txt").open("wb") as f:
        subprocess.run([sys.executable, BASE/"rows.py", "decode", "published.roar"],
                       cwd=p, stdout=f, check=True)
    subprocess.run([sys.executable, BASE/"rows.py", "encode", "rows.txt", "roundtrip.roar"],
                   cwd=p, check=True)
    result = pyroaring.BitMap.deserialize((p/"roundtrip.roar").read_bytes())
    assert list(result) == list(native)
    assert native.serialize() != (p/"roundtrip.roar").read_bytes()
    cycle = dict(members=len(result), text_bytes=(p/"rows.txt").stat().st_size,
                 released_sha=sha(native.serialize()), reencoded_sha=sha((p/"roundtrip.roar").read_bytes()))
print(json.dumps(dict(pyroaring=pyroaring.__version__, croaring=pyroaring.__croaring_version__,
                      cases=observations, cli_cycle=cycle), indent=2))
