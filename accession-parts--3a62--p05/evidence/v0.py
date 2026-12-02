"""A fixed-vector experiment, independent of the production validator."""
import hashlib
import json

expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
arrivals = [(2, None), (2, None), (1, 2)]
seen = set()
observations = []
for count, (ordinal, total) in enumerate(arrivals, 1):
    seen.add(ordinal)
    bound = total or max(seen)
    observations.append(dict(attempts=count, received=sorted(seen),
                             holes=sorted(set(range(1, bound + 1)) - seen),
                             tail_unknown=total is None))
fixity = {s: hashlib.sha256(s.encode()).hexdigest() == expected for s in ["abc", "abd"]}
assert observations[1] == dict(attempts=2, received=[2], holes=[1], tail_unknown=True)
assert observations[2]["holes"] == [] and not observations[2]["tail_unknown"]
assert fixity == {"abc": True, "abd": False}
print(json.dumps(dict(arrivals=arrivals, observations=observations, fixity=fixity), indent=2))
