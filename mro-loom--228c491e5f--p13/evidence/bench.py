"""Time cold construction, including all ancestors, for a linear chain."""
import platform
import statistics
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loom import analyze, graph

print(f"{platform.system()}, CPython {platform.python_version()}; median of 3; seconds")
for size in (80, 160, 320):
    declarations = {f"T{i}": [f"T{i-1}"] if i else [] for i in range(size)}
    classes = graph({"classes": declarations})
    times = []
    for _ in range(3):
        start = perf_counter()
        result = analyze(classes, f"T{size - 1}")
        times.append(perf_counter() - start)
        assert result["ok"] and len(result["order"]) == size + 1
    print(size, f"{statistics.median(times):.6f}")
