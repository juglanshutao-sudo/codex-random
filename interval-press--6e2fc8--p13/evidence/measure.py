"""Deterministic 32 KiB inputs. Run from the project with python3 -B evidence/measure.py."""
from pathlib import Path
import platform
import random
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from press import pack, parse

blocks = bytes(range(256)) * 128
permutation = list(blocks)
random.Random(731).shuffle(permutation)
signals = b"".join(bytes([min(255, (tick // 16) % 8 + int(tick % 41 == 0))]) for tick in range(32768))
print(platform.python_implementation(), platform.python_version(), platform.machine(), "3-run medians")
print("input\traw_bytes\tarchive_bytes\tpayload_bits\tpack_ms\tvalidated_unpack_ms")
for name, data in [("constant", b"K" * 32768), ("cyclic", blocks),
                   ("shuffled", bytes(permutation)), ("synthetic_sensor", signals)]:
    pack_ms, unpack_ms = [], []
    for _ in range(3):
        begin = perf_counter()
        packed = pack(data)
        middle = perf_counter()
        archive = parse(packed)
        assert archive.recover() == data
        end = perf_counter()
        pack_ms.append((middle - begin) * 1000)
        unpack_ms.append((end - middle) * 1000)
    print(f"{name}\t{len(data)}\t{len(packed)}\t{archive.bits}\t{median(pack_ms):.1f}\t{median(unpack_ms):.1f}")
