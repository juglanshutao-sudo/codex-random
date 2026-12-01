"""Core feasibility check on an independently recognizable four-colour strip."""
from hashlib import sha256
from itertools import cycle, islice

frames = [bytes([v] * 64) for v in (19, 71, 137, 237)]
encoded = b''.join(frame[start:start + 4] for start, frame in
                   zip(range(0, 64, 4), cycle(frames)))
for offset, expected in zip(range(0, 16, 4), frames):
    holes = [x for x in range(64) if (x - offset) % 16 < 4]
    assert bytes(encoded[x] for x in holes) == expected[:16]
    print(f"offset {offset:2}px = {offset * .1875:4.2f}mm; 16/64 open; all match")
print("strip sha256", sha256(encoded).hexdigest())
