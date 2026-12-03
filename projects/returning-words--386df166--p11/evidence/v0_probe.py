"""Throwaway decision experiment, run independently of the completed CLI."""
import re

def candidates(text, word):
    folded = text.casefold().rstrip('.,!?…”')
    return folded.endswith(word), re.search(r"(?<![\w’-])" + re.escape(word) + r"$", folded) is not None

cases = [("A light.”", True), ("A LIGHT…", True), ("A flashlight", False),
         ("A half-light", False), ("A poet’s daylight", False)]
for line, expected in cases:
    naive, whole = candidates(line, "light")
    print(f"{line:<22} suffix={naive!s:5} lexical={whole!s:5} expected={expected}")
    assert whole == expected

order = "ABCDEF"
for _ in range(6):
    print(order)
    order = "".join(order[i] for i in (5, 0, 4, 1, 3, 2))
assert order == "ABCDEF"
