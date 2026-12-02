"""Minimal counterexample to union-only payload completeness."""
inventory = {"data/plate", "data/index"}
manifests = {
    "manifest-sha256.txt": {"data/index", "data/plate"},
    "manifest-sha512.txt": {"data/index"},
}

print("union-only accepts:", set.union(*manifests.values()) == inventory)
for source, rows in manifests.items():
    print(source, "missing:", sorted(inventory - rows))
assert set.union(*manifests.values()) == inventory
assert inventory - manifests["manifest-sha512.txt"] == {"data/plate"}
