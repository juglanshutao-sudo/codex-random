"""V0 executable risk gate, retained independently of the reporting CLI."""
import json
import math
from compound import CASES, audit


def measure():
    result = {}
    for t in (0, 5):
        summary, buckets, _ = audit(6, CASES["zero-mix"], 16, t, 12)
        largest_residual = max(abs(b["residual"]) for b in buckets)
        g0_delta = abs(buckets[0]["reference"] - math.exp(-4.5))
        assert g0_delta < 1e-15 and largest_residual < 1e-12
        result[t] = {"worst_bucket_residual":largest_residual, "g0_delta":g0_delta,
                     "max_prefix_error":summary["max_prefix_error"]}
    _, stride, _ = audit(6, CASES["stride-3"], 16, 0, 12)
    assert all(b["reference"] == 0 for b in stride if b["k"] % 3)
    assert stride[2]["explained_wrap"] > 0.1
    result["stride3_bucket2"] = stride[2]
    return result


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
