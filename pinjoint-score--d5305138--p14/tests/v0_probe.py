"""Known-answer probe for the rejected 'translate then snap' contact method."""
import json
import math

original = [(0.0, 0.0), (0.6, -0.8), (0.0, -1.6)]
shifted = [(x + 0.8, y) for x, y in original]
shifted[-1] = original[-1]
lengths = [math.dist(shifted[i], shifted[i + 1]) for i in range(2)]
error = max(abs(v - 1.0) for v in lengths)
print(json.dumps({"method": "translate_then_snap_rejected_baseline", "lengths": lengths, "max_length_error": error, "required_tolerance": 1e-9, "expected_failure": True}, indent=2))
assert error < 1e-9, "Naive contact enforcement stretches the calf; solve root and joint configuration together."
