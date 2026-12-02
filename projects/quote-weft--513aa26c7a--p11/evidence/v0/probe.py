"""First pencil model. Enumerate the four tuples so the raw trace fits on a page."""
from collections import Counter
from itertools import product
import json

quote = "A tea?"
slots = [["ATE", "AT"], ["A", "AX"]]
cases = []
for answers in product(*slots):
    letters = Counter("".join(answers))
    target = Counter(c for c in quote.upper() if c.isalpha())
    cases.append({"answers": answers, "missing": dict(target - letters),
                  "excess": dict(letters - target), "match": letters == target})
assert [case["answers"] for case in cases if case["match"]] == [("ATE", "A")]
print(json.dumps({"quote": quote, "initials": "AA", "trials": cases}, indent=2))
