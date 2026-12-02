"""V0: does retrying a release repair an incompatible cycle? Python 3."""
from itertools import product
import json

# Each tuple lists the acceptable version of the other component.
requires = {"bridge": {"new": "v2", "old": "v1"},
            "reader": {"v2": "old", "v1": "old"}}
observations = []
for bridge, reader in product(requires["bridge"], requires["reader"]):
    valid = requires["bridge"][bridge] == reader and requires["reader"][reader] == bridge
    observations.append({"bridge": bridge, "reader": reader, "valid": valid})
assert [(row["bridge"], row["reader"]) for row in observations if row["valid"]] == [("old", "v1")]
print(json.dumps(observations, indent=2))
