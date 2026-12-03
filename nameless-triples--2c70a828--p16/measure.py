"""Paired search cost on symmetric controls. Elapsed times depend on the machine."""
import hashlib
import json
import platform
from statistics import median
from time import perf_counter_ns

from graphcanon import canonicalize


def complete_bipartite(n):
    arcs = {(f"_:a{i}", "<urn:edge>", f"_:b{j}") for i in range(n) for j in range(n)}
    return arcs | {(b,p,a) for a,p,b in arcs}


def main():
    measurements = []
    repetitions = 5
    cases = [(f"K{n},{n}", complete_bipartite(n)) for n in (2,3,4)]
    cases.append(("directed cycle 8", {(f"_:v{i}", "<urn:edge>", f"_:v{(i+1)%8}") for i in range(8)}))
    for name, graph in cases:
        samples = {False: [], True: []}
        results = {}
        for i in range(repetitions):
            for cut in ((False, True) if i%2 == 0 else (True, False)):
                start = perf_counter_ns()
                r = canonicalize(graph, 100000, prune=cut)
                samples[cut].append(round((perf_counter_ns()-start)/1e6,4))
                assert r["status"] == "complete"
                results[cut] = r
        assert results[False]["lines"] == results[True]["lines"]
        checksum = hashlib.sha256(("\n".join(results[True]["lines"])+"\n").encode()).hexdigest()
        detail = {}
        for cut, r in results.items():
            detail["exact_swaps" if cut else "exhaustive"] = {
                "partitions": r["expanded"], "leaves": r["leaves"],
                "swap_checks": r["symmetry"]["swap_checks"],
                "ms": samples[cut], "median_ms": median(samples[cut])}
        measurements.append({"graph":name, "triples": len(graph), "sha256": checksum, **detail})
    print(json.dumps({"python": platform.python_version(), "clock": "perf_counter_ns",
                      "paired_repetitions": repetitions, "cases": measurements},indent=2))


if __name__ == "__main__":
    main()
