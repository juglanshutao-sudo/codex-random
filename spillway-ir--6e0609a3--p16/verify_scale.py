"""Time the complete verifier on blocks with N simultaneously live inputs."""
from statistics import median
from time import perf_counter

from alloc import build
from verify import verify


def wide_block(n):
    lines = [f"%x{i}:i32 = const {i}" for i in range(n)]
    total = "%x0"
    for i in range(1, n):
        lines.append(f"%s{i}:i32 = add {total}, %x{i}")
        total = f"%s{i}"
    return "\n".join([*lines, f"ret i32 {total}"])


if __name__ == "__main__":
    for n in (1000, 2000, 4000):
        bundle = build(wide_block(n), 2)
        times = []
        for _ in range(3):
            t0 = perf_counter()
            verify(bundle)
            times.append(perf_counter()-t0)
        print(f"live={n} target_pcs={len(bundle['target']['code'])} median_seconds={median(times):.4f}")
