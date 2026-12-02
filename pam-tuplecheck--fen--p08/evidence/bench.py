"""Time a repeatable RGB8 and RGB16 pipeline against a chosen tuplecheck.py."""
import importlib.util
import io
from pathlib import Path
import statistics
import sys
import time


def sample(module, bits):
    unit = b'\xfa\x03\x7f' if bits == 8 else b'\x01\x08\x43\x02\xab\xcd'
    frame = (f'P7\nWIDTH 1024\nHEIGHT 768\nDEPTH 3\nMAXVAL {(1 << bits) - 1}\nENDHDR\n'.encode()
             + unit * (1024 * 768))
    timings = []
    for _ in range(5):
        before = time.perf_counter()
        row, = module.frames(io.BytesIO(frame))
        timings.append(time.perf_counter() - before)
    print(f'{bits} bit RGB, bytes={len(frame)}, median seconds={statistics.median(timings):.6f}, '
          f'min={row["minimum"]}, max={row["maximum"]}, sha256={row["sha256"]}')


if __name__ == '__main__':
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'tuplecheck.py'
    spec = importlib.util.spec_from_file_location('pam_bench_program', source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for bits in (8, 16):
        sample(module, bits)
