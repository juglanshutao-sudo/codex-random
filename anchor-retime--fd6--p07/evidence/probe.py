"""Hand-built edit decision timeline, independent from the retimer."""
from fractions import Fraction

# First 6 s is played at 80% speed. Last 6 s plays normally after it.
# A one-second silent leader precedes both portions.
markers = [(0, 1000), (6000, 8500), (12000, 14500)]
source = 9000
observed = 1000 + 7500 + 3000

def line(a, b):
    return a[1] + Fraction((source - a[0]) * (b[1] - a[1]), b[0] - a[0])

print("method,source_ms,observed_target_ms,predicted_ms,error_ms")
for label, value in [
    ("first-anchor shift", source + 1000),
    ("first-to-last straight line", line(markers[0], markers[-1])),
    ("local bracketing anchors", line(markers[1], markers[2])),
]:
    print(f"{label},{source},{observed},{value},{value - observed}")
    if label == "local bracketing anchors":
        assert value == observed
    else:
        assert value != observed
