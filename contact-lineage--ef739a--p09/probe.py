"""Minimal RFC 6350 section 7.1.3 identity probe, independent of the parser."""
def keys(raw, sources):
    pairs = (entry.split(".") for entry in raw.split(","))
    return {(local, sources[source]) for local, source in pairs}

before = keys("4.2,5.1", {"1": "A", "2": "B"})
after = keys("5.1,5.2", {"1": "C", "2": "A"})
print("before", sorted(before), "after", sorted(after))
print("shared", sorted(before & after))
assert before & after == {("5", "A")}
assert not keys("5.1", {"1": "A"}) & keys("5.1", {"1": "B"})
print("PASS: renumbered common identity, distinct raw-number collision")
