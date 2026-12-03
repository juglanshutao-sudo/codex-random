"""V0: demonstrate the circular-justification bug in a deletion baseline."""
import json

rules = [("seed", "a"), ("a", "b"), ("b", "a")]
before = {"seed", "a", "b"}
counted = before - {"seed"}
while True:
    remaining = {v for v in counted if any(p in counted and q == v for p, q in rules)}
    if remaining == counted:
        break
    counted = remaining

grounded = set()
while True:
    derived = {q for p, q in rules if p in grounded} - grounded
    if not derived:
        break
    grounded.update(derived)
print(json.dumps({"rules": rules, "before": sorted(before), "withdraw": "seed",
                  "supported_edge_baseline": sorted(counted),
                  "least_closure": sorted(grounded)}, indent=2))
