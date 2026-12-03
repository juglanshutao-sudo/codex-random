"""V0 probe: remove the only external support for a two-node recursive cycle."""
import json

edges = {("a", "b"), ("b", "a")}
known = {"a", "b"}
roots = set()  # just retracted root(a)
while doomed := {x for x in known if x not in roots and
                 not any(y in known and z == x for y, z in edges)}:
    known -= doomed
oracle = set(roots)
while new := {z for y, z in edges if y in oracle} - oracle:
    oracle |= new
print(json.dumps({"retracted": ["root", "a"], "cycle": sorted(edges),
                  "reference_count_survivors": sorted(known),
                  "recompute_survivors": sorted(oracle), "counterexample": known != oracle}))
assert known != oracle
