"""Compare Python peak allocations with a fixed segment repeated 8, 64 and 512 times."""
import gc
import io
from pathlib import Path
import sys
import tracemalloc

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inode_ledger import inspect, iter_segments

sample = Path(__file__).with_name('libarchive-rescue.cpio').read_bytes()
for copies in (8, 64, 512):
    for form in ('full', 'segmented'):
        source = io.BufferedReader(io.BytesIO(sample * copies))
        gc.collect()
        tracemalloc.start()
        if form == 'full':
            count = len(inspect(source)['segments'])
        else:
            count = sum(1 for _ in iter_segments(source))
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert count == copies
        print(copies, form, peak, 'bytes')
