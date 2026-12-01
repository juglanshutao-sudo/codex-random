"""Enumerate words directly on the two locker tables, without product search."""
from itertools import product
import json
from pathlib import Path

samples = Path(__file__).resolve().parents[1] / "examples"
left, right = [json.loads((samples / name).read_text()) for name in ("locker.json", "jammed.json")]


def observe(machine, word):
    state = machine["initial"]
    output = []
    for symbol in word:
        edge = machine["states"][state][symbol]
        state = edge["next"]
        output.append(edge["out"])
    return output


for length in range(4):
    disagreements = []
    for word in product(sorted(left["alphabet"]), repeat=length):
        a, b = observe(left, word), observe(right, word)
        if a != b:
            disagreements.append((word, a, b))
    print(f"length {length}, checked {2**length}, disagreements {disagreements}")
    if length < 3:
        assert not disagreements
    else:
        assert disagreements == [(("tap", "tap", "turn"), ["beep", "beep", "open"], ["beep", "beep", "locked"])]
