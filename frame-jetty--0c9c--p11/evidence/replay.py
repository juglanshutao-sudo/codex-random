"""Independent short-vector and bounded-overflow replay. Run from project root."""
import itertools
from pathlib import Path
import random
import sys
import tracemalloc

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from framejetty import encode_chunks, receive

def expected(payload):
    """Whole-record oracle: split on zeros, then slice each nonzero run into groups."""
    blocks = []
    for run in payload.split(b'\0'):
        full = len(run) // 254
        for index in range(full):
            blocks.append(b'\xff'+run[index*254:(index+1)*254])
        tail = run[full*254:]
        blocks.append(bytes([len(tail)+1])+tail)
    return b''.join(blocks)+b'\0'

total = 0
rng = random.Random(124)
samples = itertools.chain(
    (bytes(t) for n in range(11) for t in itertools.product((0,7),repeat=n)),
    (bytes(rng.getrandbits(8) for _ in range(800)) for _ in range(100)),
    (b'Z'*n+b'\0'+b'T'*m for n,m in itertools.product((0,253,254,255,508),repeat=2)),
)
for payload in samples:
    oracle = expected(payload)
    wire = b''.join(encode_chunks([payload]))
    if payload and len(payload.rsplit(b'\0',1)[-1]) % 254 == 0 and payload[-1] != 0:
        assert oracle[:-2]+b'\0' == wire
    else:
        assert wire == oracle
    assert next(receive([oracle])).payload == payload
    total += 1
print('Independent zero-split wire vectors:',total)
chunk = b'Q' * 32768
tracemalloc.start()
events = list(receive(itertools.chain(itertools.repeat(chunk,256), [b'\0\2K\0']), 256))
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
assert [(e.error,e.offset,e.payload) for e in events] == [('over_limit',256,None),(None,None,b'K')]
assert peak < 65536
print('8 MiB over-limit interval, limit 256; next valid payload K; traced peak under 64 KiB:',peak)
