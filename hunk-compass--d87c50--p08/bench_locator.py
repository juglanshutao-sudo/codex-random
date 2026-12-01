"""Compare the shipped matcher to the V1 matcher on deterministic repeated context."""
import json
import platform
from statistics import median
from time import perf_counter_ns

from compass import candidates


def v1_candidates(source, anchor):
    if not anchor:
        return []
    return [
        i + 1 for i in range(len(source) - len(anchor) + 1)
        if source[i] == anchor[0] and source[i:i + len(anchor)] == anchor
    ]


class CountedLine:
    comparisons = 0

    def __init__(self, content):
        self.content = content

    def __eq__(self, other):
        CountedLine.comparisons += 1
        return self.content == other.content


def comparisons(matcher, source, anchor):
    # Distinct wrapper objects prevent list identity shortcuts during measurement.
    counted_source = [CountedLine(s) for s in source]
    counted_anchor = [CountedLine(s) for s in anchor]
    CountedLine.comparisons = 0
    match = matcher(counted_source, counted_anchor)
    return match, CountedLine.comparisons


def timed(matcher, source, anchor):
    samples = []
    for _ in range(5):
        start = perf_counter_ns()
        result = matcher(source, anchor)
        samples.append((perf_counter_ns() - start) / 1e6)
    return result, samples


def run():
    repeated, terminal = b"# pending\n", b"retry = true\n"
    records = []
    for length, width in [(4096, 128), (8192, 256), (16384, 512)]:
        source = [repeated] * (length - 1) + [terminal]
        pattern = [repeated] * (width - 1) + [terminal]
        record = {"source_lines": length, "anchor_lines": width,
                  "expected_matches": [length - width + 1]}
        for name, matcher in [("v1", v1_candidates), ("v3", candidates)]:
            result, sampling = timed(matcher, source, pattern)
            counted, work = comparisons(matcher, source, pattern)
            if result != counted or result != record["expected_matches"]:
                raise AssertionError((name, counted, result))
            record[name] = {"matches": result, "line_equalities": work,
                            "samples_ms": sampling, "median_ms": median(sampling)}
        records.append(record)
    return {"python": platform.python_version(), "workload": "long equal prefix, single final match",
            "records": records}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
