"""Measure the narrow-outlet two-site family. Run from the project root."""
from pathlib import Path
from statistics import median
import sys
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from burning import Graph

print("multiplicity,total_firings,median_stabilize_seconds")
for m in (10**4, 10**5, 10**6, 10**24, 10**100):
    graph = Graph(dict(vertices=["a","b","s"],sink="s",
                       edges=[["a","b",m],["b","s",1]],chips={"a":2*m+1,"b":0}))
    times = []
    for _ in range(21):
        start = perf_counter()
        stable, fires, flux = graph.stabilize()
        times.append(perf_counter() - start)
        assert (stable, fires, flux) == ({"a":1,"b":m},{"a":m+2,"b":m},m)
    print(m,sum(fires.values()),format(median(times),".9f"),sep=",")
