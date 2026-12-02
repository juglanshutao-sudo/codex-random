"""Fixed-order hand-check of the clock, not a scheduler."""
arrivals = [0, 1, 2]
tracks = [32, 0, 32]

def replay(order):
    clock, head, seek, waits = 0, 32, 0, []
    for request in order:
        start = max(clock, arrivals[request])
        distance = abs(head - tracks[request])
        waits.append(start - arrivals[request])
        clock = start + distance + 2
        seek += distance
        head = tracks[request]
    return seek, waits, clock

for order, expected in [([0, 2, 1], (32, [0, 0, 3], 38)),
                        ([0, 1, 2], (64, [0, 1, 34], 70))]:
    assert replay(order) == expected
    print(order, replay(order))
