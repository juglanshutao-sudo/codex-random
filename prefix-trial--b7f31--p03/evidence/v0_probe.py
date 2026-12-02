"""Small design probe: derive the node skeleton from an explicit prefix set."""
from collections import defaultdict

keys = {"car", "cart", "carbon", "cat"}
children = defaultdict(set)
prefixes = {""}
for key in keys:
    for depth, char in enumerate(key):
        children[key[:depth]].add(char)
        prefixes.add(key[:depth + 1])

survivors = {
    prefix for prefix in prefixes
    if not prefix or prefix in keys or len(children[prefix]) != 1
}
print("plain nodes", len(prefixes), sorted(prefixes))
print("radix nodes", len(survivors), sorted(survivors))
print("internal terminal 'car'", "car" in survivors and "car" in keys)
print("query ends inside compressed label 'carb'", "carb" in prefixes and "carb" not in survivors)
assert survivors == {"", "ca", "car", "carbon", "cart", "cat"}
assert len(prefixes) == 9
