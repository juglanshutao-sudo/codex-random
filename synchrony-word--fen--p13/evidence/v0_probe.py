"""Brute force all shorter words for a known four-state slow example."""
from itertools import product
import json
from pathlib import Path

dfa = json.loads((Path(__file__).resolve().parents[1] / "samples/cerny4.json").read_text())
count = 0
for length in range(10):
    for word in product(dfa["alphabet"], repeat=length):
        ends = []
        for start in dfa["states"]:
            q = start
            for letter in word:
                q = dfa["transitions"][q][letter]
            ends.append(q)
        count += 1
        if len(set(ends)) == 1:
            print(f"First reset word {''.join(word)}; length {length}; final states {ends}")
            print(f"Words examined in length/alphabet order: {count}")
            assert length == 9
            raise SystemExit
raise AssertionError("expected a length-nine reset word")
