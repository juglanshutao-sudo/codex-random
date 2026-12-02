"""Compare the prespecified 2016-12-31 midpoint with naive UT1-UTC interpolation."""
from decimal import Decimal as D
from pathlib import Path

samples = Path(__file__).resolve().parents[1] / "samples"
daily = (samples / "finals2016.txt").read_text().splitlines()
leaps = {}
for line in (samples / "leap-seconds.list").read_text().splitlines():
    if line and line[0].isdigit():
        ntp, delta = line.split()[:2]
        leaps[int(ntp) // 86400 + 15020] = int(delta)
def offset(day):
    return leaps[max(k for k in leaps if k <= day)]

left, right = (D(line[154:165]) for line in daily[1:3])
a, b = offset(57753), offset(57754)
plain = (left + right) / 2
actual = (left - a + right - b) / 2 + a
print(f"MJD 57753.5  ΔAT {a}→{b} s  raw-linear {plain} s  continuous {actual} s  error {plain - actual} s")
assert actual == D("-0.40823125")
assert plain - actual == D("0.5")
assert right == D("0.5912975")
