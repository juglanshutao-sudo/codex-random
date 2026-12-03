"""Paired, warmed comparisons. Each recorded timing includes the same incremental digest."""
import hashlib
import json
import platform
import statistics
import time
import tracemalloc

from nfc import StreamNFC, normalize, tables


def run(method, text, width):
    h = hashlib.sha256()
    peak_tail = None
    if method == "whole":
        h.update(normalize(text).encode())
    elif method == "stream":
        stream = StreamNFC()
        for start in range(0, len(text), width):
            h.update(stream.feed(text[start:start+width]).encode())
        h.update(stream.finish().encode())
        peak_tail = stream.peak_pending
    else:
        for start in range(0, len(text), width):
            h.update(normalize(text[start:start+width]).encode())
    return h.hexdigest(), peak_tail


def main():
    tables()
    n = 32768
    tile = "目录 A\u0301 / 각 / ো / D\u0307\u0323\n"
    normalized = "目录 Á / 각 / ো / Ḍ\u0307\n"
    datasets = {
        "mixed": (tile * 1200, normalized * 1200),
        "descending_classes": ("B" + "\u0305\u0323" * n, "Ḅ" + "\u0323" * (n-1) + "\u0305" * n),
        "ascii": ("plain-text/index\n" * 1800, "plain-text/index\n" * 1800),
    }
    results = []
    for name, (text, expected) in datasets.items():
        digest = hashlib.sha256(expected.encode()).hexdigest()
        methods = [("whole", len(text)), ("stream", 1), ("per_chunk", 1),
                   ("stream", 256), ("per_chunk", 256)]
        measurements = {(m,w): [] for m,w in methods}
        for method, width in methods:
            run(method, text[:1024], width)
        # Rotate which method runs first; retain each observation in execution order.
        for rep in range(3):
            for method, width in methods[rep:] + methods[:rep]:
                t0, c0 = time.perf_counter(), time.process_time()
                actual, tail = run(method, text, width)
                wall, cpu = time.perf_counter()-t0, time.process_time()-c0
                if method != "per_chunk" and actual != digest:
                    raise AssertionError((name, method, width))
                measurements[(method,width)].append(dict(rep=rep+1, wall_s=wall, cpu_s=cpu))
        for method, width in methods:
            tracemalloc.start()
            actual, tail = run(method, text, width)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            times = measurements[(method,width)]
            median = statistics.median(x["wall_s"] for x in times)
            results.append(dict(dataset=name, input_scalars=len(text), input_bytes=len(text.encode()),
                                method=method, chunk_scalars=width, samples=times,
                                median_scalars_s=round(len(text)/median),
                                python_peak_bytes=peak, peak_pending=tail, expected_sha256=digest,
                                output_sha256=actual, correct=(actual == digest)))
    print(json.dumps(dict(python=platform.python_version(), platform=platform.platform(),
                          method_order="one warmup, rotate timed order, separate memory pass",
                          results=results), indent=2))


if __name__ == "__main__":
    main()
