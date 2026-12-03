"""A deliberately independent, exhaustive two-row oracle."""
import itertools
import json
from pathlib import Path
from unicodedata import category

spec = json.loads(Path(__file__).with_name("input.json").read_text())
def legal(pair):
    texts = [[c for c in line[1] if category(c)[0] == "L"] for line in pair]
    return ("".join(x[0] for x in texts) == spec["head"]
            and "".join(x[-1] for x in texts) == spec["tail"]
            and len({x[2] for x in pair}) == len(pair))

observed = [[line[0] for line in p] for p in itertools.product(spec["bank"], repeat=2) if legal(p)]
locked = [spec["bank"][i] for i in spec["double_lock"]]
assert observed == spec["expected"] and not legal(locked)
print(json.dumps({"trial_count":4, "solutions":observed, "repeated_lock_feasible":legal(locked)}, ensure_ascii=False, indent=2))
