"""Minimal order-sensitive voice-merging experiment; no SMF parser involved."""
def first_collision(events):
    active = set()
    for tick, source, on in events:
        if on:
            if active:
                return tick, min(active), source
            active.add(source)
        else:
            active.remove(source)
    return None


if __name__ == "__main__":
    start = [(0, 42, True)]
    off, on = (120, 42, False), (120, 44, True)
    end = [(240, 44, False)]
    for label, events, expected in [
        ("release-then-hit", start + [off, on] + end, None),
        ("hit-then-release", start + [on, off] + end, (120, 42, 44)),
        ("overlap", start + [(100, 44, True), off] + end, (100, 42, 44)),
    ]:
        observed = first_collision(events)
        print(label, observed)
        assert observed == expected
