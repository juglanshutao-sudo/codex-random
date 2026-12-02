"""Measure a constant-stack loop; tracemalloc adds overhead to the timing."""
import json
import platform
import time
import tracemalloc
from chalkback import VM, compact

rows = []
for window in (0, 3, 128, 2048):
    tracemalloc.start()
    start = time.perf_counter()
    vm = VM("loop: push 0\njz loop\nhalt", window)
    for _ in range(20_000):
        vm.step()
    duration = time.perf_counter() - start
    retained, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rows.append(dict(window=window, steps=vm.steps, history=len(vm.history),
                     retained_bytes=retained, peak_bytes=peak, seconds=round(duration, 4),
                     certificate_bytes=len(compact(vm.trace()).encode())))
print(json.dumps({"python": platform.python_version(), "runs": rows}, indent=2))
