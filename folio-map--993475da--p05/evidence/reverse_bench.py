"""Compare exact inverse and exhaustive forward lookup on an in-memory map."""
from pathlib import Path
from statistics import median
import sys
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from labels import LabelMap, Section

def scan(mapping, query):
    hits = []
    for page in range(1, mapping.pages + 1):
        if mapping.label(page) == query:
            if hits and hits[-1][1] + 1 == page:
                hits[-1][1] = page
            else:
                hits.append([page, page])
    return hits

if __name__ == "__main__":
    for count in (1000, 100_000, 500_000):
        mapping = LabelMap(count, [Section(1, "decimal"), Section(count//4, "literal", "Plate"),
                                   Section(count//2, "decimal"), Section(count, "roman-upper")])
        queries = ("Plate", "1", "I", "001")
        t0 = perf_counter()
        oracle = [scan(mapping, q) for q in queries]
        baseline = perf_counter() - t0
        timings = []
        for _ in range(51):
            t0 = perf_counter()
            result = [mapping.find(q) for q in queries]
            timings.append(perf_counter() - t0)
            assert result == oracle
        print(f"pages={count} rules=4 queries=4 exhaustive_ms={baseline*1000:.3f} "
              f"inverse_median_ms={median(timings)*1000:.3f} identical=True")
