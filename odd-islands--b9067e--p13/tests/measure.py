"""Local elapsed time for a nonempty-barrier family; synthetic graphs."""
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from checker import verify
from matching import solve

print(platform.python_implementation(), platform.python_version(), platform.machine())
for n in (40, 80, 160):
    small = {f'L{i}' for i in range(n // 2 - 1)}
    large = {f'R{i}' for i in range(n // 2 + 1)}
    graph = {v: large if v in small else small for v in small | large}
    times = []
    for _ in range(3):
        start = perf_counter()
        cert = solve(graph)
        times.append(perf_counter() - start)
        result = verify(graph, cert)
        assert result['pairs'] == len(small) and set(cert['barrier']) == small
    print(f'n={n} m={len(small)*len(large)} pairs={len(small)} '
          f'three_seconds={[round(t,4) for t in times]} median={median(times):.4f}')
