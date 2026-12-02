"""A hand-checkable input pair for the minimum counter experiment."""
import json
from counters import assess, scores, summarize

pairs = ("XZYY", "XYYZ")
observations = []
for stream in pairs:
    exact, sketches = summarize(stream, 2)
    result = assess(exact, sketches[0], threshold=1)
    observations.append(dict(events=list(stream), exact=dict(sorted(exact.items())),
                             minimum=result["absent_ceiling"], keys=result["keys"],
                             possible=scores(result["reports"]["possible"])))
assert [row["minimum"] for row in observations] == [1, 2]
assert [row["possible"]["fp"] for row in observations] == [0, 1]
print(json.dumps(observations, indent=2))
