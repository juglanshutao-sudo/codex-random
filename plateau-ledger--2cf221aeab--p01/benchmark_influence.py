"""Measure rank-and-selected-details behavior on a fixed 160-station series."""
import hashlib
import json
import platform
import time
import tracemalloc
from random import Random
from influence import ranking, stations

rng = Random(784921)
data = stations((i, i/100+rng.uniform(-1.,1.)) for i in range(160) for _ in range(1+i%5))
tracemalloc.start()
start = time.perf_counter()
result = ranking(data, detail=37)
elapsed = time.perf_counter()-start
_,peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
blob = json.dumps(result,sort_keys=True,separators=(",",":")).encode()
print(json.dumps(dict(stations=len(data),deletions=len(result["ranking"]),
                      survivor_evaluations=len(data)*(len(data)-1),selected_station=37,
                      output_sha256=hashlib.sha256(blob).hexdigest(),
                      traced_bytes=peak,seconds_with_tracing=elapsed,
                      python=platform.python_version())))
