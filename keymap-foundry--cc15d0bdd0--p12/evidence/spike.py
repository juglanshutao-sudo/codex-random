"""Hand-written MTS frame with exact 440 Hz, +50 cents and a no-change word."""
from pathlib import Path
from receiver import receive

data = bytes.fromhex("F0 7F 7F 08 02 00 03 3C 45 00 00 3D 45 40 00 3E 7F 7F 7F F7")
print(data.hex(" "))
got = receive(data, 0)
for key, expected in ((60, 6900), (61, 6950), (62, 6200)):
    print(key, expected, got[key])
    assert abs(expected - got[key]) < 1e-7
